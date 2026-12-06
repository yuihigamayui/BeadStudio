import assert from 'node:assert/strict';
import {inspectPattern} from './.tests/patternInsights.js';

const board = Array.from({length: 7}, () => Array(7).fill(null));
board[3][2] = 'A1';
board[3][3] = 'A2';
board[3][4] = 'A3';
assert.deepEqual(inspectPattern(board, 2), {multipleComponents: false, insufficientMargin: false});

board[3][3] = null;
assert.deepEqual(inspectPattern(board, 2), {multipleComponents: true, insufficientMargin: false});
const saved = JSON.parse(JSON.stringify(board));
assert.deepEqual(inspectPattern(saved, 2), {multipleComponents: true, insufficientMargin: false});

board[4][3] = 'A2';
assert.equal(inspectPattern(board, 2).multipleComponents, true);
board[4][2] = board[4][4] = 'A2';
assert.equal(inspectPattern(board, 2).multipleComponents, false);

board[3][1] = 'A1';
assert.equal(inspectPattern(board, 2).insufficientMargin, true);
assert.equal(inspectPattern(board, 1).insufficientMargin, false);
board[3][0] = 'A1';
assert.equal(inspectPattern(board).insufficientMargin, true);
assert.deepEqual(inspectPattern([[null]]), {multipleComponents: false, insufficientMargin: false});
console.log('Review checks: connected, split, reopened, reconnected, margin, edge and empty grids passed.');
