import Core

public struct Person: Greeter, Named {
    public let name: String
    public init(name: String) { self.name = name }
}
