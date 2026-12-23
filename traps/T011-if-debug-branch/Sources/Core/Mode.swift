public func mode() -> String {
    #if DEBUG
    return "debug"
    #else
    return "release"
    #endif
}
