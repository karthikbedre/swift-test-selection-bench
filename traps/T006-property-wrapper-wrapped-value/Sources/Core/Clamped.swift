@propertyWrapper
public struct Clamped {
    private var value = 0
    public init(wrappedValue: Int) { self.wrappedValue = wrappedValue }
    public var wrappedValue: Int {
        get { value }
        set { value = min(max(newValue, 0), 10) }
    }
}
