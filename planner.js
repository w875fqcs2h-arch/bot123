(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  root.FarmPlanner = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  function text(value) {
    return value === null || value === undefined ? '' : String(value).trim();
  }

  function minutes(value) {
    const parsed = Number(value);
    return Number.isFinite(parsed) && parsed >= 0 ? Math.round(parsed) : 0;
  }

  function createEmptyState() {
    return { version: 1, places: [], routes: [] };
  }

  function normalizeState(value) {
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      throw new Error('Ungültiges Planer-Format.');
    }

    const seenPlaceIds = new Set();
    const places = (Array.isArray(value.places) ? value.places : [])
      .map(function (place, index) {
        const source = place && typeof place === 'object' ? place : {};
        const baseId = text(source.id) || 'ort-' + (index + 1);
        let id = baseId;
        let suffix = 2;
        while (seenPlaceIds.has(id)) {
          id = baseId + '-' + suffix;
          suffix += 1;
        }
        seenPlaceIds.add(id);
        return {
          id: id,
          kind: source.kind === 'zone' ? 'zone' : 'dungeon',
          name: text(source.name) || 'Ort ' + (index + 1),
          zone: text(source.zone),
          durationMinutes: minutes(source.durationMinutes),
          loot: text(source.loot),
          notes: text(source.notes)
        };
      });

    const placeIds = new Set(places.map(function (place) { return place.id; }));
    const seenRouteIds = new Set();
    const routes = (Array.isArray(value.routes) ? value.routes : [])
      .map(function (route, index) {
        const source = route && typeof route === 'object' ? route : {};
        const baseId = text(source.id) || 'route-' + (index + 1);
        let id = baseId;
        let suffix = 2;
        while (seenRouteIds.has(id)) {
          id = baseId + '-' + suffix;
          suffix += 1;
        }
        seenRouteIds.add(id);
        const stopIds = Array.isArray(source.stopIds)
          ? source.stopIds.map(text).filter(function (stopId) { return placeIds.has(stopId); })
          : [];
        return {
          id: id,
          name: text(source.name) || 'Route ' + (index + 1),
          stopIds: stopIds
        };
      });

    return { version: 1, places: places, routes: routes };
  }

  function parseState(serialized) {
    let value;
    try {
      value = JSON.parse(serialized);
    } catch (error) {
      throw new Error('Die Datei enthält kein gültiges JSON.');
    }
    return normalizeState(value);
  }

  function exportState(state) {
    return JSON.stringify(normalizeState(state), null, 2) + '\n';
  }

  function formatMinutes(value) {
    const total = minutes(value);
    const hours = Math.floor(total / 60);
    const rest = total % 60;
    if (hours && rest) {
      return hours + ' h ' + rest + ' min';
    }
    if (hours) {
      return hours + ' h';
    }
    return rest + ' min';
  }

  function calculateRoute(state, route) {
    const placesById = new Map(state.places.map(function (place) { return [place.id, place]; }));
    const zones = [];
    const missingStopIds = [];
    let totalMinutes = 0;

    route.stopIds.forEach(function (stopId) {
      const place = placesById.get(stopId);
      if (!place) {
        missingStopIds.push(stopId);
        return;
      }
      totalMinutes += place.durationMinutes;
      if (place.kind === 'dungeon' && place.zone && !zones.includes(place.zone)) {
        zones.push(place.zone);
      }
    });

    return {
      totalMinutes: totalMinutes,
      formattedMinutes: formatMinutes(totalMinutes),
      stopCount: route.stopIds.length,
      zones: zones,
      missingStopIds: missingStopIds
    };
  }

  function moveRouteStop(route, index, offset) {
    const target = index + offset;
    if (index < 0 || index >= route.stopIds.length || target < 0 || target >= route.stopIds.length) {
      return route;
    }
    const stopIds = route.stopIds.slice();
    const temporary = stopIds[index];
    stopIds[index] = stopIds[target];
    stopIds[target] = temporary;
    return { id: route.id, name: route.name, stopIds: stopIds };
  }

  return {
    createEmptyState: createEmptyState,
    normalizeState: normalizeState,
    parseState: parseState,
    exportState: exportState,
    formatMinutes: formatMinutes,
    calculateRoute: calculateRoute,
    moveRouteStop: moveRouteStop
  };
});
