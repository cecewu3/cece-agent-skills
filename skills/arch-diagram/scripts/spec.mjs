// Validate the data model before either the HTML renderer or the text exporters see it.
export const themes = ['terminal', 'blueprint', 'drafting', 'whiteboard', 'brutalism', 'crt', 'saas', 'isometric'];
const palette = 'blue cyan green amber purple red orange text dim faint bl cy gr am pu rd or'.split(' ');
const statuses = ['ok', 'warn', 'dev', 'off', 'none', 'done'];
const bound = 8192;

function fail(path, message) {
  throw new Error(`${path}: ${message}`);
}

function choice(...values) {
  return (value, path) => {
    if (!values.includes(value)) fail(path, 'expected one of ' + values.join(', '));
  };
}

function number(min, max, integer = false) {
  return (v, path) => {
    if (!Number.isFinite(v) || v < min || v > max || (integer && !Number.isInteger(v))) {
      fail(path, `expected ${integer ? 'an integer' : 'a number'} between ${min} and ${max}`);
    }
  };
}

function list(check, max, min = 0) {
  return (v, path) => {
    if (!Array.isArray(v) || v.length < min || v.length > max) fail(path, `expected an array with ${min}–${max} entries`);
    v.forEach((item, i) => check(item, `${path}[${i}]`));
  };
}

function record(fields, required = []) {
  return (v, path) => {
    if (v === null || typeof v !== 'object' || Array.isArray(v)) fail(path, 'expected an object');
    for (const k of required) {
      if (!Object.hasOwn(v, k)) fail(path + '.' + k, 'missing required field');
    }
    for (const [k, item] of Object.entries(v)) {
      if (!Object.hasOwn(fields, k)) {
        const shown = /^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(k) ? ' ' + k : '';
        fail(path, 'unknown field' + shown);
      }
      fields[k](item, path + '.' + k);
    }
  };
}

function text(v, path) {
  if (typeof v !== 'string' || v.length > 2048 || /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(v)) {
    fail(path, 'expected text up to 2048 characters (tabs and line breaks are allowed)');
  }
}

function id(v, path) {
  if (typeof v !== 'string' || !/^[A-Za-z0-9_][A-Za-z0-9_-]{0,63}$/.test(v) ||
      Object.hasOwn(Object.prototype, v) || v === 'prototype') fail(path, 'expected a safe identifier (1–64 ASCII letters, digits, _ or -)');
}

function lang(v, path) {
  if (typeof v !== 'string' || v.length > 64) fail(path, 'expected a language tag such as zh-CN or en');
  try { Intl.getCanonicalLocales(v); } catch { fail(path, 'invalid language tag'); }
}

const flag = choice(true, false);
const coord = number(-bound, bound);
const dimension = number(1, bound);
const position = number(0, bound);
const color = choice(...palette);
const side = choice('t', 'b', 'l', 'r');
const lines = (v, p) => Array.isArray(v) ? list(text, 32)(v, p) : text(v, p);
const box = { id, x: position, y: position, w: dimension, h: dimension, color };

function point(v, path) {
  if (!Array.isArray(v) || v.length !== 2) fail(path, 'expected [x,y]');
  coord(v[0], path + '[0]'); coord(v[1], path + '[1]');
}
function anchor(v, path) {
  if (Array.isArray(v)) {
    if (v.length === 3) { point(v.slice(0, 2), path); side(v[2], path + '[2]'); }
    else point(v, path);
    return;
  }
  const match = typeof v === 'string' && v.length <= 100 &&
    /^([\w-]+)(?:\.([tblr]))?(?:@(-?\d+(?:\.\d+)?)(px)?)?$/.exec(v);
  if (!match) fail(path, 'expected a point or an anchor such as worker.t@0.5');
  id(match[1], path);
  if (match[3] !== undefined) (match[4] ? coord : number(0, 1))(Number(match[3]), path);
}
function rail(v, path) {
  const match = typeof v === 'string' && v.length <= 32 && /^[xy]:(-?\d+(?:\.\d+)?)$/.exec(v);
  if (!match) fail(path, 'expected x:N or y:N');
  coord(Number(match[1]), path);
}

const legend = { id, label: text, color };
const group = record({ ...box, label: text, short: text, solid: flag, labelRight: flag }, ['x', 'y', 'w', 'h']);
const note = record({ ...box, text, align: choice('left', 'center', 'right'), dim: flag }, ['x', 'y', 'w', 'text']);
const row = record({ id, name: text, ref: text, desc: text, tag: text, bar: position, color, bright: flag }, ['name']);
const item = record({ icon: text, title: text, lines, alignTo: id, top: position, hl: flag });
const node = record({
  ...box, layer: id, kind: choice('box', 'rail'), title: text, short: text, sub: text, text, lines,
  rows: list(row, 64), pipeline: list(text, 32), footer: text, items: list(item, 32),
  status: choice(...statuses), statusText: text, dashed: flag,
}, ['id', 'x', 'y', 'w']);
const logFields = { who: text, what: text, detail: text, color };
function edgeLog(v, path) {
  if (v === false) return;
  if (typeof v === 'string') text(v, path);
  else record(logFields)(v, path);
}
const edge = record({
  id, from: anchor, to: anchor, flow: id, color, dash: flag, label: text, mid: coord, rail,
  via: list(point, 16), straight: flag, arrow: choice(false, true, 'both'), joint: choice(false, true, 'hollow'),
  startDot: choice(false, true, 'hollow'), packet: flag, labelSide: choice('above', 'below', 'left', 'right'),
  labelSeg: number(1, 35, true), labelOffset: point, labelPos: point, labelColor: color,
  labelAnchor: choice('start', 'middle', 'end'), log: edgeLog,
}, ['from', 'to']);
const dot = record({ at: anchor, color, hollow: flag }, ['at']);
function logRow(v, path) {
  if (!Array.isArray(v)) return record({ t: text, ...logFields })(v, path);
  if (v.length !== 5) fail(path, 'expected [time, who, color, what, detail]');
  [text, text, color, text, text].forEach((check, i) => check(v[i], `${path}[${i}]`));
}
function columns(v, path) {
  if (typeof v !== 'string' || v.length > 80) fail(path, 'expected four CSS grid columns');
  const parts = v.trim().split(/\s+/);
  if (parts.length !== 4 || !parts.every(part => {
    if (part === 'auto') return true;
    const m = /^(\d+(?:\.\d+)?)(px|fr)$/.exec(part);
    return m && +m[1] > 0 && +m[1] <= (m[2] === 'px' ? bound : 64);
  })) fail(path, 'use four columns with px, fr or auto');
}
const log = record({
  title: text, y: position, cols: columns, rows: list(logRow, 48),
  live: (v, p) => typeof v === 'boolean' ? flag(v, p) : record({ rows: number(1, 32, true) })(v, p),
});
const spec = record({
  lang, pageTitle: text, title: text, subtitle: text, width: number(120, 4096, true), theme: choice(...themes),
  direction: choice('LR', 'RL', 'TB', 'TD', 'BT'), layers: list(record(legend, ['id', 'label']), 24),
  flows: list(record({ ...legend, dash: flag }, ['id', 'label']), 24), groups: list(group, 48),
  nodes: list(node, 120, 1), notes: list(note, 80), edges: list(edge, 240), dots: list(dot, 160),
  log, footer: record({ cwd: text, cmd: text, note: text }), wireLegend: flag,
  statusLabels: record(Object.fromEntries(statuses.map(name => [name, text]))),
}, ['nodes']);

export function validateSpec(v) {
  spec(v, 'spec');
  function register(set, key, path) {
    if (set.has(key)) fail(path, 'duplicate identifier ' + key);
    set.add(key);
  }
  const anchors = new Set();
  const rows = new Set();
  const reserved = new Set(['spec', 'fit', 'stage', 'wires', 'head', 'log', 'status', '__diag', 'isoRoot', 'isoWrap', 'isoFoot']);
  for (const [section, entries] of [['nodes', v.nodes], ['groups', v.groups || []], ['notes', v.notes || []]]) {
    for (const [i, entry] of entries.entries()) {
      const path = `${section}[${i}]`;
      if (entry.id) register(anchors, entry.id, path + '.id');
      for (const [j, r] of (entry.rows || []).entries()) {
        if (r.id) { register(anchors, r.id, `${path}.rows[${j}].id`); rows.add(r.id); }
      }
    }
  }
  for (const key of anchors) {
    if (reserved.has(key) || /^ck\d+$|^a-(?:blue|cyan|green|amber|purple|red|orange|text|dim|faint)$/.test(key)) {
      fail('id', 'reserved renderer identifier ' + key);
    }
  }
  const legends = {};
  for (const key of ['layers', 'flows']) {
    legends[key] = new Set();
    (v[key] || []).forEach((l, i) => register(legends[key], l.id, `${key}[${i}].id`));
  }
  function known(set, key, path) {
    if (!set.has(key)) fail(path, 'unknown identifier ' + key);
  }
  v.nodes.forEach((n, i) => {
    if (n.layer) known(legends.layers, n.layer, `nodes[${i}].layer`);
    if (n.items && n.kind !== 'rail') fail(`nodes[${i}].items`, 'items require kind "rail"');
    (n.items || []).forEach((it, j) => {
      if (it.alignTo) known(rows, it.alignTo, `nodes[${i}].items[${j}].alignTo`);
    });
  });
  function knownAnchor(ref, path) {
    if (typeof ref === 'string') known(anchors, ref.split(/[.@]/)[0], path);
  }
  const edgeIds = new Set();
  let segmentBudget = 0;
  (v.edges || []).forEach((e, i) => {
    if (e.id) register(edgeIds, e.id, `edges[${i}].id`);
    if (e.flow) known(legends.flows, e.flow, `edges[${i}].flow`);
    knownAnchor(e.from, `edges[${i}].from`); knownAnchor(e.to, `edges[${i}].to`);
    segmentBudget += e.via ? 2 * (e.via.length + 1) : 4;
  });
  if (segmentBudget > 1024) fail('edges', 'too many routed segments; split the diagram');
  (v.dots || []).forEach((d, i) => knownAnchor(d.at, `dots[${i}].at`));
}
