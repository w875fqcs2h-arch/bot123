const test = require('node:test');
const assert = require('node:assert/strict');
const planner = require('../planner.js');

test('formatMinutes formats hours and remaining minutes', () => {
  assert.equal(planner.formatMinutes(0), '0 min');
  assert.equal(planner.formatMinutes(45), '45 min');
  assert.equal(planner.formatMinutes(60), '1 h');
  assert.equal(planner.formatMinutes(95), '1 h 35 min');
});

test('calculateRoute sums durations and collects unique zones', () => {
  const state = planner.normalizeState({
    places: [
      { id: 'a', kind: 'dungeon', name: 'A', zone: 'Zone 1', durationMinutes: 20 },
      { id: 'b', kind: 'dungeon', name: 'B', zone: 'Zone 1', durationMinutes: 30 },
      { id: 'c', kind: 'dungeon', name: 'C', zone: 'Zone 2', durationMinutes: 45 },
      { id: 'travel', kind: 'zone', name: 'Reise', durationMinutes: 5 }
    ],
    routes: []
  });
  const route = { id: 'r', name: 'Route', stopIds: ['a', 'travel', 'b', 'c'] };
  const result = planner.calculateRoute(state, route);
  assert.equal(result.totalMinutes, 100);
  assert.equal(result.formattedMinutes, '1 h 40 min');
  assert.deepEqual(result.zones, ['Zone 1', 'Zone 2']);
  assert.equal(result.stopCount, 4);
  assert.deepEqual(result.missingStopIds, []);
});

test('calculateRoute reports missing stops without counting them', () => {
  const state = planner.normalizeState({
    places: [{ id: 'a', kind: 'dungeon', name: 'A', durationMinutes: 20 }],
    routes: []
  });
  const result = planner.calculateRoute(state, { id: 'r', name: 'Route', stopIds: ['a', 'missing'] });
  assert.equal(result.totalMinutes, 20);
  assert.deepEqual(result.missingStopIds, ['missing']);
});

test('moveRouteStop swaps stops and ignores invalid moves', () => {
  const route = { id: 'r', name: 'Route', stopIds: ['a', 'b', 'c'] };
  const moved = planner.moveRouteStop(route, 1, -1);
  assert.deepEqual(moved.stopIds, ['b', 'a', 'c']);
  assert.deepEqual(route.stopIds, ['a', 'b', 'c']);
  assert.equal(planner.moveRouteStop(route, 0, -1), route);
  assert.equal(planner.moveRouteStop(route, 2, 1), route);
});

test('JSON export and import preserve the planner state', () => {
  const state = planner.normalizeState({
    places: [{ id: 'a', kind: 'dungeon', name: 'A', zone: 'Zone', durationMinutes: 15, loot: 'Item' }],
    routes: [{ id: 'r', name: 'Route', stopIds: ['a'] }]
  });
  const imported = planner.parseState(planner.exportState(state));
  assert.deepEqual(imported, state);
});

test('normalizeState removes unknown route stops and repairs duplicate place ids', () => {
  const state = planner.normalizeState({
    places: [
      { id: 'same', name: 'First' },
      { id: 'same', name: 'Second' }
    ],
    routes: [{ id: 'r', name: 'Route', stopIds: ['same', 'same-2', 'unknown'] }]
  });
  assert.equal(state.places[1].id, 'same-2');
  assert.deepEqual(state.routes[0].stopIds, ['same', 'same-2']);
});

test('parseState rejects invalid JSON', () => {
  assert.throws(() => planner.parseState('{invalid'), /gültiges JSON/);
});
