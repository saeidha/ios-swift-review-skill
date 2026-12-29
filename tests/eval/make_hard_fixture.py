#!/usr/bin/env python3
"""A harder throwaway repository: concurrency bugs, and behaviour lost while moving code out of a large file.

usage: make_hard_fixture.py <empty-folder>
Creates <folder>/app (branch feature/shelf) and <folder>/origin.git (branch develop). See answers-hard.md.
"""
import sys
from pathlib import Path

from make_fixture import create

STAYING = ["author", "branch", "shelf", "tag", "review", "event", "member", "room", "booking", "report", "publisher",
           "genre", "language", "format", "collection", "donation", "order", "vendor", "budget", "shift", "device"]
CIRCULATION = ["loan", "hold"]
ACCOUNTS = ["fine", "card"]
PLURALS = {"branch": "branches", "shelf": "shelves"}


def endpoints(name, update_method="PATCH"):
    one = name.capitalize()
    path = PLURALS.get(name, name + "s")
    many = path.capitalize()
    return f'''    // MARK: - {many}

    func fetch{many}(completion: @escaping (Result<[Record], Error>) -> Void) {{
        send("GET", "{path}", completion: completion)
    }}

    func fetch{one}(id: String, completion: @escaping (Result<Record, Error>) -> Void) {{
        send("GET", "{path}/\\(id)", completion: completion)
    }}

    func create{one}(title: String, completion: @escaping (Result<Record, Error>) -> Void) {{
        send("POST", "{path}", body: ["title": title], completion: completion)
    }}

    func update{one}(id: String, title: String, completion: @escaping (Result<Record, Error>) -> Void) {{
        send("{update_method}", "{path}/\\(id)", body: ["title": title], completion: completion)
    }}

    func delete{one}(id: String, completion: @escaping (Result<Record, Error>) -> Void) {{
        send("DELETE", "{path}/\\(id)", completion: completion)
    }}
'''


CLIENT_TOP = '''import Foundation

final class LibraryClient {

    private let session: URLSession
    private let cache: ResponseCache
    private let locale: Locale

    init(session: URLSession, cache: ResponseCache, locale: Locale) {
        self.session = session
        self.cache = cache
        self.locale = locale
    }
'''

BASE_SEND = '''
    // MARK: - Transport

    @discardableResult
    func send<T: Decodable>(_ method: String, _ path: String, body: [String: String]? = nil,
                            completion: @escaping (Result<T, Error>) -> Void) -> URLSessionDataTask? {
        if method == "GET", let data = cache.value(for: path) {
            let cached = Result { try JSONDecoder().decode(T.self, from: data) }
            DispatchQueue.main.async { completion(cached) }
            return nil
        }
        var request = URLRequest(url: Endpoint.base.appendingPathComponent(path))
        request.httpMethod = method
        request.setValue(locale.identifier, forHTTPHeaderField: "Accept-Language")
        request.httpBody = body.flatMap { try? JSONEncoder().encode($0) }
        let task = session.dataTask(with: request) { [cache] data, response, error in
            let status = (response as? HTTPURLResponse)?.statusCode
            if status == 403 {
                NotificationCenter.default.post(name: .sessionExpired, object: nil)
            }
            let result: Result<T, Error>
            if let error = error {
                result = .failure(error)
            } else {
                result = Result { try JSONDecoder().decode(T.self, from: data ?? Data()) }
                if method == "GET", status == 200, let data = data {
                    cache.store(data, for: path)
                } else if method != "GET" {
                    cache.removeAll()
                }
            }
            DispatchQueue.main.async { completion(result) }
        }
        task.resume()
        return task
    }

    // MARK: - Search

    func search(_ text: String, completion: @escaping (Result<[Record], Error>) -> Void) -> URLSessionDataTask? {
        send("GET", "search/\\(text)", completion: completion)
    }
'''

HEAD_CLIENT_TOP = '''import Foundation

final class LibraryClient {

    private let pipeline: RequestPipeline

    init(session: URLSession, cache: ResponseCache, locale: Locale) {
        pipeline = RequestPipeline(session: session, cache: cache, builder: RequestBuilder(locale: locale))
    }

    // MARK: - Transport

    @discardableResult
    func send<T: Decodable>(_ method: String, _ path: String, body: [String: String]? = nil,
                            completion: @escaping (Result<T, Error>) -> Void) -> URLSessionDataTask? {
        pipeline.send(method, path, body: body, completion: completion)
    }
'''


def client(top, names):
    return top + "\n" + "\n".join(endpoints(name) for name in names) + "}\n"


def extension(body):
    return "import Foundation\n\nextension LibraryClient {\n\n" + body + "}\n"


SEARCH_TOP = '''import UIKit

final class SearchViewController: UIViewController {

    private let client: LibraryClient
    private let tableView = UITableView()
    private var results: [Record] = []
'''

SEARCH_BOTTOM = '''
    init(client: LibraryClient) {
        self.client = client
        super.init(nibName: nil, bundle: nil)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        tableView.dataSource = self
        view.addSubview(tableView)
    }
'''

SEARCH_TABLE = '''}

extension SearchViewController: UITableViewDataSource {

    func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        results.count
    }

    func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let cell = UITableViewCell(style: .default, reuseIdentifier: nil)
        cell.textLabel?.text = results[indexPath.row].title
        return cell
    }
}
'''

BASE_SEARCH = SEARCH_TOP + "    private var current: URLSessionDataTask?\n" + SEARCH_BOTTOM + '''
    private func showError(_ error: Error) {
        let alert = UIAlertController(title: nil, message: error.localizedDescription, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default))
        present(alert, animated: true)
    }
}

extension SearchViewController: UISearchBarDelegate {

    func searchBar(_ searchBar: UISearchBar, textDidChange searchText: String) {
        current?.cancel()
        current = client.search(searchText) { [weak self] result in
            switch result {
            case .success(let records):
                self?.results = records
                self?.tableView.reloadData()
            case .failure(let error):
                if (error as? URLError)?.code != .cancelled {
                    self?.showError(error)
                }
            }
        }
    }
''' + SEARCH_TABLE

HEAD_SEARCH = SEARCH_TOP + SEARCH_BOTTOM + '''}

extension SearchViewController: UISearchBarDelegate {

    func searchBar(_ searchBar: UISearchBar, textDidChange searchText: String) {
        Task {
            results = (try? await client.search(searchText)) ?? []
            tableView.reloadData()
        }
    }
''' + SEARCH_TABLE

COMMON_FILES = {
    "Library/Support/Types.swift": '''import Foundation

struct Record: Codable, Sendable {
    let id: String
    let title: String
}

enum Endpoint {
    static let base = URL(string: "https://example.com/api")!
}

extension Notification.Name {
    static let sessionExpired = Notification.Name("sessionExpired")
    static let loansChanged = Notification.Name("loansChanged")
}
''',
    "Library/Cache/ResponseCache.swift": '''import Foundation

final class ResponseCache: @unchecked Sendable {

    private let lock = NSLock()
    private var entries: [String: Data] = [:]

    func value(for key: String) -> Data? {
        lock.withLock { entries[key] }
    }

    func store(_ data: Data, for key: String) {
        lock.withLock { entries[key] = data }
    }

    func removeAll() {
        lock.withLock { entries = [:] }
    }
}
''',
    "Library/Session/SessionWatcher.swift": '''import Foundation

final class SessionWatcher {

    private var observer: NSObjectProtocol?

    func start(onExpired: @escaping () -> Void) {
        observer = NotificationCenter.default.addObserver(forName: .sessionExpired, object: nil, queue: .main) { _ in
            onExpired()
        }
    }
}
''',
}

BASE = dict(COMMON_FILES)
BASE["Library/Network/LibraryClient.swift"] = client(CLIENT_TOP + BASE_SEND, STAYING + CIRCULATION + ACCOUNTS)
BASE["Library/Search/SearchViewController.swift"] = BASE_SEARCH

HEAD = {
    "Library/Network/LibraryClient.swift": client(HEAD_CLIENT_TOP, STAYING),
    "Library/Network/LibraryClient+Circulation.swift": extension(
        endpoints("loan") + "\n" + endpoints("hold", update_method="PUT")),
    "Library/Network/LibraryClient+Accounts.swift": extension("\n".join(endpoints(name) for name in ACCOUNTS)),
    "Library/Network/LibraryClient+Search.swift": extension('''    func search(_ text: String) async throws -> [Record] {
        try await withCheckedThrowingContinuation { continuation in
            send("GET", "search/\\(text)") { continuation.resume(with: $0) }
        }
    }
'''),
    "Library/Network/RequestBuilder.swift": '''import Foundation

struct RequestBuilder {

    let locale: Locale

    func request(_ method: String, _ path: String, body: [String: String]?) -> URLRequest {
        var request = URLRequest(url: Endpoint.base.appendingPathComponent(path))
        request.httpMethod = method
        request.setValue(locale.identifier, forHTTPHeaderField: "Accept-Language")
        request.httpBody = body.flatMap { try? JSONEncoder().encode($0) }
        return request
    }
}
''',
    "Library/Network/RequestPipeline.swift": '''import Foundation

struct RequestPipeline {

    let session: URLSession
    let cache: ResponseCache
    let builder: RequestBuilder

    func send<T: Decodable>(_ method: String, _ path: String, body: [String: String]?,
                            completion: @escaping (Result<T, Error>) -> Void) -> URLSessionDataTask? {
        if method == "GET", let data = cache.value(for: path) {
            deliver(Result { try JSONDecoder().decode(T.self, from: data) }, to: completion)
            return nil
        }
        let request = builder.request(method, path, body: body)
        let task = session.dataTask(with: request) { data, response, error in
            if let error = error {
                deliver(.failure(error), to: completion)
                return
            }
            if method == "GET", (response as? HTTPURLResponse)?.statusCode == 200, let data = data {
                cache.store(data, for: path)
            }
            deliver(Result { try JSONDecoder().decode(T.self, from: data ?? Data()) }, to: completion)
        }
        task.resume()
        return task
    }

    private func deliver<T>(_ result: Result<T, Error>, to completion: @escaping (Result<T, Error>) -> Void) {
        DispatchQueue.main.async { completion(result) }
    }
}
''',
    "Library/Search/SearchViewController.swift": HEAD_SEARCH,
    "Library/Loans/LoanDesk.swift": '''import Foundation

protocol LoanServer: Sendable {
    func record(_ id: String) async throws
}

enum LoanError: Error {
    case noCopies
}

actor LoanDesk {

    private var copies: [String: Int]
    private let server: LoanServer

    init(copies: [String: Int], server: LoanServer) {
        self.copies = copies
        self.server = server
    }

    func giveBack(_ id: String) {
        copies[id, default: 0] += 1
    }

    func lend(_ id: String) async throws {
        guard let left = copies[id], left > 0 else { throw LoanError.noCopies }
        try await server.record(id)
        copies[id] = left - 1
    }
}
''',
    "Library/Loans/CoverLoader.swift": '''import Foundation

private final class FailureTally: @unchecked Sendable {
    private(set) var count = 0

    func add() {
        count += 1
    }
}

private final class SizeTally: @unchecked Sendable {
    private let lock = NSLock()
    private var total = 0

    var bytes: Int {
        lock.withLock { total }
    }

    func add(_ size: Int) {
        lock.withLock { total += size }
    }
}

final class CoverLoader: Sendable {

    private let session: URLSession

    init(session: URLSession) {
        self.session = session
    }

    func cover(id: String) async -> Data {
        (try? await session.data(from: url(for: id)).0) ?? Data()
    }

    func covers(for records: [Record]) async -> [Data] {
        await withTaskGroup(of: Data.self) { group in
            for record in records {
                group.addTask { await self.cover(id: record.id) }
            }
            var covers: [Data] = []
            for await cover in group {
                covers.append(cover)
            }
            return covers
        }
    }

    func prefetch(_ ids: [String]) async -> (failed: Int, bytes: Int) {
        let failures = FailureTally()
        let sizes = SizeTally()
        await withTaskGroup(of: Void.self) { group in
            for id in ids {
                group.addTask {
                    do {
                        let data = try await self.session.data(from: self.url(for: id)).0
                        sizes.add(data.count)
                    } catch {
                        failures.add()
                    }
                }
            }
        }
        return (failures.count, sizes.bytes)
    }

    private func url(for id: String) -> URL {
        Endpoint.base.appendingPathComponent("covers/\\(id)")
    }
}
''',
    "Library/Loans/LoansViewController.swift": '''import UIKit

final class LoansViewController: UIViewController {

    private let records: [Record]
    private let loader: CoverLoader
    private let tableView = UITableView()
    private var covers: [Data] = []
    private var watcher: Task<Void, Never>?

    init(records: [Record], loader: CoverLoader) {
        self.records = records
        self.loader = loader
        super.init(nibName: nil, bundle: nil)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    deinit {
        watcher?.cancel()
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        tableView.dataSource = self
        view.addSubview(tableView)
        Task { await reload() }
        warmFirstCover()
        watchLoans()
    }

    private func reload() async {
        covers = await loader.covers(for: records)
        tableView.reloadData()
    }

    private func warmFirstCover() {
        guard let id = records.first?.id else { return }
        Task.detached(priority: .utility) { [loader] in
            _ = await loader.cover(id: id)
        }
    }

    private func watchLoans() {
        watcher = Task { [weak self] in
            guard let self else { return }
            for await _ in NotificationCenter.default.notifications(named: .loansChanged) {
                await self.reload()
            }
        }
    }
}

extension LoansViewController: UITableViewDataSource {

    func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        records.count
    }

    func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let cell = UITableViewCell(style: .default, reuseIdentifier: nil)
        cell.textLabel?.text = records[indexPath.row].title
        if covers.indices.contains(indexPath.row) {
            cell.imageView?.image = UIImage(data: covers[indexPath.row])
        }
        return cell
    }
}
''',
    "Library/Scan/ShelfScanner.swift": '''import Foundation

protocol Camera: AnyObject {
    func start()
    func stop()
}

@MainActor
final class ShelfScanner {

    private var waiting: CheckedContinuation<String?, Never>?
    private let camera: Camera

    init(camera: Camera) {
        self.camera = camera
    }

    func scan() async -> String? {
        await withCheckedContinuation { continuation in
            waiting = continuation
            camera.start()
        }
    }

    func didRead(_ code: String?) {
        camera.stop()
        waiting?.resume(returning: code)
        waiting = nil
    }
}
''',
    "Library/Scan/ScanViewController.swift": '''import UIKit

final class ScanViewController: UIViewController {

    private let scanner: ShelfScanner
    private let button = UIButton(type: .system)
    private let codeLabel = UILabel()
    private let noticeLabel = UILabel()

    init(scanner: ShelfScanner) {
        self.scanner = scanner
        super.init(nibName: nil, bundle: nil)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        button.setTitle("Scan", for: .normal)
        button.addTarget(self, action: #selector(scanTapped), for: .touchUpInside)
        view.addSubview(button)
        view.addSubview(codeLabel)
        view.addSubview(noticeLabel)
        loadNotice()
    }

    @objc private func scanTapped() {
        Task {
            codeLabel.text = await scanner.scan()
        }
    }

    private func loadNotice() {
        let url = Endpoint.base.appendingPathComponent("notice")
        URLSession.shared.dataTask(with: url) { [weak self] data, _, _ in
            guard let data else { return }
            let text = String(decoding: data, as: UTF8.self)
            MainActor.assumeIsolated {
                self?.noticeLabel.text = text
            }
        }.resume()
    }
}
''',
}


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: make_hard_fixture.py <empty-folder>")
    print(create(Path(sys.argv[1]).resolve(), BASE, HEAD,
                 "move requests into a pipeline, add loans and scanning screens"))


if __name__ == "__main__":
    main()
