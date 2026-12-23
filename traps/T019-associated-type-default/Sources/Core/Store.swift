public protocol Store {
    associatedtype Key = String
}

extension Store {
    public func keyType() -> String { "\(Key.self)" }
}
