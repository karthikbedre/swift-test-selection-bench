public protocol Named { var name: String { get } }

public protocol Greeter { func greet() -> String }

extension Greeter {
    public func greet() -> String { "hello" }
}

// more defaults go here
