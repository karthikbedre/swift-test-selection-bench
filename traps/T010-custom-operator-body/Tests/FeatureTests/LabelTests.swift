import XCTest
@testable import Feature

final class LabelTests: XCTestCase {
    func testFullName() {
        XCTAssertEqual(fullName(), "Ada Lovelace")
    }
}
