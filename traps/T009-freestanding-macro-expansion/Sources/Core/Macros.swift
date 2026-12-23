@attached(member, names: named(id))
public macro AddID() = #externalMacro(module: "CoreMacros", type: "AddIDMacro")

@freestanding(expression)
public macro greeting() -> String = #externalMacro(module: "CoreMacros", type: "GreetingMacro")
