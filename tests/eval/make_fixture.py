#!/usr/bin/env python3
"""Build a throwaway repository with invented Swift code that has planted problems and traps.

usage: make_fixture.py <empty-folder>
Creates <folder>/app (branch feature/shelf) and <folder>/origin.git (branch develop). See answers.md.
"""
import subprocess
import sys
from pathlib import Path

BASE = {
    "Shelf/Service/BookService.swift": """import Foundation

final class BookService {

    private let session: URLSession
    private let tokens: TokenStore

    init(session: URLSession, tokens: TokenStore) {
        self.session = session
        self.tokens = tokens
    }

    func fetchBooks(completion: @escaping (Result<[Book], Error>) -> Void) {
        perform(retryOnUnauthorized: true, completion: completion)
    }

    private func perform(retryOnUnauthorized: Bool, completion: @escaping (Result<[Book], Error>) -> Void) {
        var request = URLRequest(url: Endpoint.books)
        request.setValue(tokens.access, forHTTPHeaderField: "Authorization")
        session.dataTask(with: request) { [weak self] data, response, error in
            if (response as? HTTPURLResponse)?.statusCode == 401, retryOnUnauthorized {
                self?.tokens.refresh {
                    self?.perform(retryOnUnauthorized: false, completion: completion)
                }
                return
            }
            let result: Result<[Book], Error>
            if let error = error {
                result = .failure(error)
            } else {
                result = Result { try JSONDecoder().decode([Book].self, from: data ?? Data()) }
            }
            DispatchQueue.main.async {
                completion(result)
            }
        }.resume()
    }
}
""",
    "Shelf/Support/DateText.swift": """import Foundation

extension Date {

    private static let shortFormatter: DateFormatter = {
        let formatter = DateFormatter()
        formatter.dateStyle = .medium
        formatter.timeStyle = .none
        return formatter
    }()

    var shortText: String {
        Date.shortFormatter.string(from: self)
    }
}
""",
    "Shelf/Support/Types.swift": """import Foundation

struct Book: Codable {
    let id: String
    let title: String
    let note: String?
    let addedAt: Date
}

enum Endpoint {
    static let books = URL(string: "https://example.com/books")!
}

protocol TokenStore: AnyObject {
    var access: String { get }
    func refresh(completion: @escaping () -> Void)
}

protocol BookStore {
    func save(_ book: Book) throws
}

protocol AnalyticsSink {
    func track(_ name: String)
}
""",
    "Shelf/List/BookListViewController.swift": """import UIKit

final class BookListViewController: UIViewController {

    private let service: BookService
    private let analytics: AnalyticsSink
    private let tableView = UITableView()
    private let emptyStateView = UILabel()
    private var books: [Book] = []

    init(service: BookService, analytics: AnalyticsSink) {
        self.service = service
        self.analytics = analytics
        super.init(nibName: nil, bundle: nil)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        tableView.dataSource = self
        view.addSubview(tableView)
        view.addSubview(emptyStateView)
        trackOpen()
        load()
    }

    private func load() {
        service.fetchBooks { [weak self] result in
            switch result {
            case .success(let books):
                self?.books = books
                self?.emptyStateView.isHidden = !books.isEmpty
                self?.tableView.reloadData()
            case .failure(let error):
                self?.showError(error)
            }
        }
    }

    private func showError(_ error: Error) {
        let alert = UIAlertController(title: nil, message: error.localizedDescription, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default))
        present(alert, animated: true)
    }

    private func trackOpen() {
        analytics.track("shelf_open")
    }
}

extension BookListViewController: UITableViewDataSource {

    func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        books.count
    }

    func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let cell = UITableViewCell(style: .subtitle, reuseIdentifier: nil)
        let book = books[indexPath.row]
        cell.textLabel?.text = book.title
        cell.detailTextLabel?.text = book.addedAt.shortText
        return cell
    }
}
""",
}

HEAD = {
    "Shelf/Service/BookService.swift": """import Foundation

final class BookService {

    private let session: URLSession
    private let tokens: TokenStore

    init(session: URLSession, tokens: TokenStore) {
        self.session = session
        self.tokens = tokens
    }

    func fetchBooks(completion: @escaping (Result<[Book], Error>) -> Void) {
        session.dataTask(with: makeRequest()) { data, _, error in
            if let error = error {
                completion(.failure(error))
                return
            }
            completion(Result { try JSONDecoder().decode([Book].self, from: data ?? Data()) })
        }.resume()
    }

    private func makeRequest() -> URLRequest {
        var request = URLRequest(url: Endpoint.books)
        request.setValue(tokens.access, forHTTPHeaderField: "Authorization")
        return request
    }
}
""",
    "Shelf/Support/BookAnalytics.swift": """import Foundation

struct BookAnalytics {

    let sink: AnalyticsSink

    func trackOpen() {
        sink.track("shelf_open")
    }
}
""",
    "Shelf/List/BookListViewController.swift": """import UIKit

final class BookListViewController: UIViewController {

    private let service: BookService
    private let analytics: BookAnalytics
    private let tableView = UITableView()
    private var books: [Book] = []

    init(service: BookService, analytics: BookAnalytics) {
        self.service = service
        self.analytics = analytics
        super.init(nibName: nil, bundle: nil)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    deinit {
        NotificationCenter.default.removeObserver(self)
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        tableView.dataSource = self
        view.addSubview(tableView)
        NotificationCenter.default.addObserver(self, selector: #selector(shelfChanged),
                                               name: .shelfChanged, object: nil)
        analytics.trackOpen()
        load()
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) { [weak self] in
            self?.tableView.reloadData()
        }
    }

    @objc private func shelfChanged() {
        load()
    }

    private func load() {
        service.fetchBooks { [weak self] result in
            switch result {
            case .success(let books):
                self?.books = books
                self?.tableView.reloadData()
                UIView.animate(withDuration: 0.2) {
                    self?.tableView.alpha = 1
                }
            case .failure(let error):
                self?.showError(error)
            }
        }
    }

    private func showError(_ error: Error) {
        let alert = UIAlertController(title: nil, message: error.localizedDescription, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default))
        present(alert, animated: true)
    }
}

extension BookListViewController: UITableViewDataSource {

    func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        books.count
    }

    func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let cell = UITableViewCell(style: .subtitle, reuseIdentifier: nil)
        let book = books[indexPath.row]
        let formatter = DateFormatter()
        formatter.dateStyle = .medium
        cell.textLabel?.text = book.title
        cell.detailTextLabel?.text = formatter.string(from: book.addedAt)
        return cell
    }
}

extension Notification.Name {
    static let shelfChanged = Notification.Name("shelfChanged")
}
""",
    "Shelf/Detail/BookDetailViewController.swift": """import UIKit

final class BookDetailViewController: UIViewController {

    private let book: Book
    private let store: BookStore
    private let syncer: BookSyncer
    private let banner = UILabel()
    private let statusLabel = UILabel()
    private let yearFormatter: DateFormatter

    init(book: Book, store: BookStore, syncer: BookSyncer) {
        self.book = book
        self.store = store
        self.syncer = syncer
        yearFormatter = DateFormatter()
        yearFormatter.dateFormat = "yyyy"
        super.init(nibName: nil, bundle: nil)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        statusLabel.text = yearFormatter.string(from: book.addedAt)
        view.addSubview(statusLabel)
        bind()
        showBanner()
        dimWhileRefreshing()
    }

    func save() {
        try? store.save(book)
        statusLabel.text = "Saved"
    }

    private func bind() {
        syncer.onChange = {
            self.statusLabel.text = self.book.title
        }
    }

    private func showBanner() {
        view.addSubview(banner)
        guard let note = book.note else { return }
        banner.text = note
    }

    private func dimWhileRefreshing() {
        view.alpha = 0.5
        syncer.refresh { [weak self] in
            DispatchQueue.main.async {
                self?.view.alpha = 1
            }
        }
    }

    private func headline() -> String {
        book.title.uppercased()
    }
}
""",
    "Shelf/Detail/BookSyncer.swift": """import Foundation

final class BookSyncer {

    var onChange: (() -> Void)?
    private var pending: [() -> Void] = []

    func refresh(completion: @escaping () -> Void) {
        pending.append(completion)
        DispatchQueue.global().async { [weak self] in
            self?.finish()
        }
    }

    private func finish() {
        let callbacks = pending
        pending = []
        callbacks.forEach { $0() }
        onChange?()
    }
}
""",
}


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=fixture", "-c", "user.email=fixture@example.com", *args],
                   check=True, capture_output=True, text=True)


def write(repo, files):
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        git(repo, "add", name)


def create(root, base, head, message):
    """A repository in <root>/app with `base` on develop and `head` on feature/shelf."""
    origin, app = root / "origin.git", root / "app"
    app.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    git(app, "init", "-q")
    git(app, "checkout", "-q", "-b", "develop")
    write(app, base)
    git(app, "commit", "-qm", "add book shelf")
    git(app, "remote", "add", "origin", str(origin))
    git(app, "push", "-q", "origin", "develop")
    git(app, "checkout", "-q", "-b", "feature/shelf")
    write(app, head)
    git(app, "add", "-u")
    git(app, "commit", "-qm", message)
    return app


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: make_fixture.py <empty-folder>")
    print(create(Path(sys.argv[1]).resolve(), BASE, HEAD, "simplify book service and add book detail screen"))


if __name__ == "__main__":
    main()
