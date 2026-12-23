import XCTest
@testable import Feature

final class GreetingTests: XCTestCase {
    func testGreeting() {
        XCTAssertEqual(greeting("Sam"), "Welcome, Sam")
    }
}
