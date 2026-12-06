@resultBuilder
public enum ListBuilder {
    public static func buildBlock(_ parts: String...) -> [String] { parts }
}

public func list(@ListBuilder _ content: () -> [String]) -> String { content().joined(separator: ", ") }
