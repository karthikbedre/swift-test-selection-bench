import XCTest
@testable import Feature

final class CheckoutTests: XCTestCase {
    func testTotal() {
        XCTAssertEqual(total(100), 120)
    }
}
