"""Check truthful manual-estimator labels without audio or browser interaction."""
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]

JS = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const source = fs.readFileSync(process.argv[1], 'utf8');
assert.ok(source.includes('Baseline proximity score'));
assert.ok(source.includes('not the probability of accuracy'));
assert.ok(source.includes('not a reliable measurement'));
assert.ok(source.includes('not a validated interval'));
assert.ok(!source.includes('Confidence Level'));
assert.ok(!source.includes('% confidence'));
assert.ok(!source.includes('Height range:'));

const start = source.indexOf('window.calculateHeight = function(frequency, gender) {');
const end = source.indexOf('\n            };', start);
assert.ok(start >= 0 && end > start);
const window = {};
new Function('window', source.slice(start, end + 15))(window);

const displayStart = source.indexOf('function displayResult(data) {');
const displayEnd = source.indexOf('\n            }', displayStart);
assert.ok(displayStart >= 0 && displayEnd > displayStart);
const names = ['heightResult', 'heightRange', 'heightResultImperial', 'heightRangeImperial',
               'confidenceBar', 'confidenceText', 'resultCard', 'loadingIndicator'];
const nodes = Object.fromEntries(names.map(name => [name, {textContent: '', style: {}}]));
const display = new Function(...names,
    source.slice(displayStart, displayEnd + 14) + '\nreturn displayResult;')(
    ...names.map(name => nodes[name]));
for (const [frequency, mode, expected] of [
    [120, 'male', [177, 176, 178, 1, '5\'9.7"']],
    [210, 'female', [164, 163, 165, 1, '5\'4.6"']],
    [89, 'male', [182.8, 180.2, 185.3, 0.78, '6\'0"']]
]) {
    const result = window.calculateHeight(frequency, mode);
    assert.deepEqual([result.height, result.lower_bound, result.upper_bound,
                      result.confidence, result.imperial.height], expected);
    display(result);
    assert.equal(nodes.heightResult.textContent, result.height + ' cm');
    assert.equal(nodes.heightRange.textContent,
                 'Illustrative range: ' + result.lower_bound + ' to ' + result.upper_bound + ' cm');
    assert.equal(nodes.heightRangeImperial.textContent, 'Illustrative range: ' + result.imperial.range);
    assert.equal(nodes.heightResultImperial.textContent, result.imperial.height);
    assert.equal(nodes.confidenceText.textContent,
                 Math.round(result.confidence * 100) + '/100 (not accuracy)');
    assert.equal(nodes.confidenceBar.style.width, Math.round(result.confidence * 100) + '%');
    assert.equal(nodes.resultCard.style.display, 'block');
    assert.equal(nodes.loadingIndicator.style.display, 'none');
}
console.log('Three manual estimates preserve numerical outputs and truthful labels.');
"""

class StaticScoreLabelTests(unittest.TestCase):
    def test_manual_result_does_not_claim_probability_or_validated_range(self):
        result = subprocess.run(
            ['node', '-e', JS, str(ROOT / 'deployment/static_index.html')],
            check=True, capture_output=True, text=True, timeout=30,
        )
        self.assertIn('Three manual estimates preserve numerical outputs', result.stdout)


if __name__ == '__main__':
    unittest.main()
