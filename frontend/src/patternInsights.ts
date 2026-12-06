import type {Matrix} from './selection';

export type Difficulty = {
  level: '入门' | '初级' | '进阶' | '高阶';
  colorCount: number;
  transitionRate: number;
};

export function assessDifficulty(matrix: Matrix): Difficulty {
  const height = matrix.length;
  const width = matrix[0]?.length || 0;
  let beads = 0;
  let transitions = 0;
  let occupiedPairs = 0;
  const colors = new Set<string>();

  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const code = matrix[y][x];
      if (!code) continue;
      beads++;
      colors.add(code);
      for (const [nx, ny] of [[x + 1, y], [x, y + 1]]) {
        const adjacent = matrix[ny]?.[nx];
        if (adjacent) {
          occupiedPairs++;
          if (adjacent !== code) transitions++;
        }
      }
    }
  }

  const transitionRate = transitions / Math.max(1, occupiedPairs);
  const levelValue = Math.min(colors.size / 24, 1) * 24 +
    Math.min(transitionRate / .65, 1) * 35 +
    Math.min(beads / 2000, 1) * 16 +
    Math.min(width * height / 10000, 1) * 10;
  const level = levelValue < 25 ? '入门' : levelValue < 45 ? '初级' : levelValue < 68 ? '进阶' : '高阶';
  return {level, colorCount: colors.size, transitionRate};
}


// Use four-neighbor connectivity and the same edge rule as the API.
export function inspectPattern(matrix: Matrix, marginCells = 0) {
  const height = matrix.length;
  const width = matrix[0]?.length ?? 0;
  const margin = Math.max(1, marginCells);
  const remaining = new Set<number>();
  let insufficientMargin = false;

  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      if (!matrix[y][x]) continue;
      remaining.add(y * width + x);
      if (x < margin || y < margin || width - 1 - x < margin || height - 1 - y < margin) {
        insufficientMargin = true;
      }
    }
  }

  const start = remaining.values().next().value;
  const pending: number[] = [];
  if (start !== undefined) {
    remaining.delete(start);
    pending.push(start);
  }
  while (pending.length) {
    const cell = pending.pop()!;
    const x = cell % width;
    if (x > 0 && remaining.delete(cell - 1)) pending.push(cell - 1);
    if (x < width - 1 && remaining.delete(cell + 1)) pending.push(cell + 1);
    if (remaining.delete(cell - width)) pending.push(cell - width);
    if (remaining.delete(cell + width)) pending.push(cell + width);
  }
  return {multipleComponents: remaining.size > 0, insufficientMargin};
}
