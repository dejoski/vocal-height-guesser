"""Exercise the real manual estimator's imperial formatting with fictional inputs."""
import subprocess
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

JS = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const source = fs.readFileSync(process.argv[1], 'utf8');
const start = source.indexOf('window.calculateHeight = function(frequency, gender) {');
const end = source.indexOf('\n            };', start);
assert.ok(start >= 0 && end > start);
const window = {};
new Function('window', source.slice(start, end + 15))(window);
const calc = window.calculateHeight;

function assertImperial(formatted, cm) {
    const match = /^(\d+)'(\d+(?:\.\d+)?)"$/.exec(formatted);
    assert.ok(match, formatted);
    const feet = Number(match[1]);
    const inches = Number(match[2]);
    assert.ok(inches >= 0 && inches < 12, formatted);
    assert.equal(Math.round((feet * 12 + inches) * 10), Math.round(cm / 2.54 * 10));
}

assert.equal(calc(89, 'male').imperial.height, '6\'0"');
assert.equal(calc(89, 'auto').imperial.height, '6\'0"');
assert.equal(calc(99.5, 'male').imperial.range.split(' - ')[1], '6\'0"');
for (const [f, gender, height, lower, upper, confidence] of [
    [120, 'male', 177, 176, 178, 1],
    [210, 'female', 164, 163, 165, 1],
    [89, 'male', 182.8, 180.2, 185.3, 0.78]
]) {
    const result = calc(f, gender);
    assert.deepEqual([result.height, result.lower_bound, result.upper_bound, result.confidence],
                     [height, lower, upper, confidence]);
}
let tested = 0;
for (const mode of ['male', 'female', 'auto']) {
    for (let tenth = 800; tenth <= 3000; tenth++) {
        const result = calc(tenth / 10, mode);
        assertImperial(result.imperial.height, result.height);
        const [lower, upper] = result.imperial.range.split(' - ');
        assertImperial(lower, result.lower_bound);
        assertImperial(upper, result.upper_bound);
        assert.equal(result.imperial.total_inches, Math.round(result.height / 2.54 * 10) / 10);
        tested++;
    }
}
assert.equal(tested, 6603);
console.log('Manual imperial formatting: ' + tested + ' synthetic input cases.');
"""

class StaticImperialTests(unittest.TestCase):
    def test_manual_estimator_normalizes_rounded_inches(self):
        result = subprocess.run(
            ['node', '-e', JS, str(ROOT / 'deployment/static_index.html')],
            check=True, capture_output=True, text=True, timeout=30,
        )
        self.assertIn('6603 synthetic input cases', result.stdout)


if __name__ == '__main__':
    unittest.main()
