import XCTest
@testable import Feature

final class PersonTests: XCTestCase {
    func testGreet() {
        XCTAssertEqual(Person(name: "Sam").greet(), "hello")
    }
}
