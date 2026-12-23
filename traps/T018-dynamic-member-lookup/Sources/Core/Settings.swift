@dynamicMemberLookup
public struct Settings {
    public var values: [String: String]
    public init(values: [String: String]) { self.values = values }
    public subscript(dynamicMember key: String) -> String { values[key] ?? "none" }
}
