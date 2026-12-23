import XCTest
@testable import Feature

final class VolumeTests: XCTestCase {
    func testLevelIsClamped() {
        var v = Volume()
        v.level = 15
        XCTAssertEqual(v.level, 10)
    }
}
