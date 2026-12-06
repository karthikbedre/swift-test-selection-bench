import XCTest
@testable import Feature

final class BannerTests: XCTestCase {
    func testBanner() {
        XCTAssertEqual(banner(), "Running in debug")
    }
}
