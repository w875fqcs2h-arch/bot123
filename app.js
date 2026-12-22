(function () {
  'use strict';

  const STORAGE_KEY = 'drakensang-farmplanner-v1';
  const planner = window.FarmPlanner;
  const elements = {
    placeForm: document.getElementById('place-form'),
    placeName: document.getElementById('place-name'),
    placeKind: document.getElementById('place-kind'),
    placeZone: document.getElementById('place-zone'),
    placeDuration: document.getElementById('place-duration'),
    placeLoot: document.getElementById('place-loot'),
    placeNotes: document.getElementById('place-notes'),
    placeList: document.getElementById('place-list'),
    routeForm: document.getElementById('route-form'),
    routeName: document.getElementById('route-name'),
    routeList: document.getElementById('route-list'),
    exportData: document.getElementById('export-data'),
    importData: document.getElementById('import-data'),
    loadExample: document.getElementById('load-example'),
    resetData: document.getElementById('reset-data'),
    status: document.getElementById('status')
  };
  let state = loadState();
  let statusTimer;

  function makeId(prefix) {
    const uuid = window.crypto && typeof window.crypto.randomUUID === 'function'
      ? window.crypto.randomUUID()
      : Date.now().toString(36) + '-' + Math.random().toString(36).slice(2);
    return prefix + '-' + uuid;
  }

  function loadState() {
    try {
      const serialized = window.localStorage.getItem(STORAGE_KEY);
      return serialized ? planner.parseState(serialized) : planner.createEmptyState();
    } catch (error) {
      return planner.createEmptyState();
    }
  }

  function saveState() {
    try {
      window.localStorage.setItem(STORAGE_KEY, planner.exportState(state));
    } catch (error) {
      showStatus('Lokales Speichern ist nicht möglich. Exportiere deine Daten als JSON.', 'warning');
    }
  }

  function showStatus(message, type) {
    window.clearTimeout(statusTimer);
    elements.status.textContent = message;
    elements.status.className = 'status visible ' + (type || 'success');
    statusTimer = window.setTimeout(function () {
      elements.status.className = 'status';
    }, 4500);
  }

  function escapeHtml(value) {
    const entities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
    return String(value).replace(/[&<>"']/g, function (character) {
      return entities[character];
    });
  }

  function findPlace(placeId) {
    return state.places.find(function (place) { return place.id === placeId; });
  }

  function findRoute(routeId) {
    return state.routes.find(function (route) { return route.id === routeId; });
  }

  function renderPlaces() {
    if (!state.places.length) {
      elements.placeList.innerHTML = '<p class="empty">Noch keine Zonen oder Dungeons erfasst.</p>';
      return;
    }

    elements.placeList.innerHTML = state.places.map(function (place) {
      const kindLabel = place.kind === 'zone' ? 'Zone / Reise' : 'Dungeon';
      const zoneText = place.kind === 'dungeon'
        ? (place.zone ? 'Zone: ' + escapeHtml(place.zone) : 'Keine Zone angegeben')
        : 'Reise- oder Zonenstopp';
      const lootText = place.loot ? '<span>Loot: ' + escapeHtml(place.loot) + '</span>' : '';
      const notesText = place.notes ? '<p>' + escapeHtml(place.notes) + '</p>' : '';
      return '<article class="card">' +
        '<div class="card-header">' +
          '<div>' +
            '<h3>' + escapeHtml(place.name) + '<span class="badge">' + kindLabel + '</span></h3>' +
            '<p>' + zoneText + '</p>' +
          '</div>' +
          '<button class="small danger" type="button" data-action="delete-place" data-id="' + escapeHtml(place.id) + '">Entfernen</button>' +
        '</div>' +
        '<div class="meta"><span>' + planner.formatMinutes(place.durationMinutes) + '</span>' + lootText + '</div>' +
        notesText +
      '</article>';
    }).join('');
  }

  function renderStops(route) {
    if (!route.stopIds.length) {
      return '<p class="empty">Diese Route hat noch keine Stopps.</p>';
    }

    return '<ol class="stop-list">' + route.stopIds.map(function (stopId, index) {
      const place = findPlace(stopId);
      if (!place) {
        return '<li class="stop warning"><div><strong>Fehlender Ort</strong><p>Der Eintrag wurde nicht gefunden.</p></div></li>';
      }
      const zoneText = place.kind === 'dungeon' && place.zone ? ' · ' + escapeHtml(place.zone) : '';
      const lootText = place.loot ? '<p>Loot: ' + escapeHtml(place.loot) + '</p>' : '';
      return '<li class="stop">' +
        '<div>' +
          '<strong>' + escapeHtml(place.name) + '</strong>' +
          '<p>' + planner.formatMinutes(place.durationMinutes) + zoneText + '</p>' +
          lootText +
        '</div>' +
        '<div class="stop-controls">' +
          '<button class="small icon" type="button" data-action="move-stop" data-route-id="' + escapeHtml(route.id) + '" data-index="' + index + '" data-offset="-1" aria-label="Stopp nach oben"' + (index === 0 ? ' disabled' : '') + '>↑</button>' +
          '<button class="small icon" type="button" data-action="move-stop" data-route-id="' + escapeHtml(route.id) + '" data-index="' + index + '" data-offset="1" aria-label="Stopp nach unten"' + (index === route.stopIds.length - 1 ? ' disabled' : '') + '>↓</button>' +
          '<button class="small danger" type="button" data-action="remove-stop" data-route-id="' + escapeHtml(route.id) + '" data-index="' + index + '">Entfernen</button>' +
        '</div>' +
      '</li>';
    }).join('') + '</ol>';
  }

  function renderRouteOptions(route, routeIndex) {
    if (!state.places.length) {
      return '<p class="empty">Lege zuerst einen Ort an.</p>';
    }
    const options = state.places.map(function (place) {
      const label = place.kind === 'zone' ? place.name + ' (Zone / Reise)' : place.name + (place.zone ? ' · ' + place.zone : '');
      return '<option value="' + escapeHtml(place.id) + '">' + escapeHtml(label) + '</option>';
    }).join('');
    return '<form class="add-stop" data-route-id="' + escapeHtml(route.id) + '">' +
      '<div class="field field-grow">' +
        '<label for="add-stop-' + routeIndex + '">Stopp hinzufügen</label>' +
        '<select id="add-stop-' + routeIndex + '" required><option value="">Ort auswählen</option>' + options + '</select>' +
      '</div>' +
      '<button class="primary" type="submit">Hinzufügen</button>' +
    '</form>';
  }

  function renderRoutes() {
    if (!state.routes.length) {
      elements.routeList.innerHTML = '<p class="empty">Noch keine Farmroute angelegt.</p>';
      return;
    }

    elements.routeList.innerHTML = state.routes.map(function (route, routeIndex) {
      const summary = planner.calculateRoute(state, route);
      const zonesText = summary.zones.length ? 'Zonen: ' + summary.zones.map(escapeHtml).join(', ') : 'Keine Zone angegeben';
      const warning = summary.missingStopIds.length
        ? '<p class="warning">Ein oder mehrere Stopps sind nicht mehr vorhanden.</p>'
        : '';
      return '<article class="card">' +
        '<div class="card-header">' +
          '<div>' +
            '<h3>' + escapeHtml(route.name) + '</h3>' +
            '<p class="meta"><span>' + summary.formattedMinutes + '</span><span>' + summary.stopCount + ' Stopps</span><span>' + zonesText + '</span></p>' +
            warning +
          '</div>' +
          '<button class="small danger" type="button" data-action="delete-route" data-id="' + escapeHtml(route.id) + '">Route löschen</button>' +
        '</div>' +
        renderStops(route) +
        renderRouteOptions(route, routeIndex) +
      '</article>';
    }).join('');
  }

  function render() {
    renderPlaces();
    renderRoutes();
  }

  function updateZoneRequirement() {
    elements.placeZone.required = elements.placeKind.value === 'dungeon';
  }

  elements.placeKind.addEventListener('change', updateZoneRequirement);

  elements.placeForm.addEventListener('submit', function (event) {
    event.preventDefault();
    const kind = elements.placeKind.value;
    const place = {
      id: makeId(kind),
      kind: kind,
      name: elements.placeName.value.trim(),
      zone: elements.placeZone.value.trim(),
      durationMinutes: Number(elements.placeDuration.value),
      loot: elements.placeLoot.value.trim(),
      notes: elements.placeNotes.value.trim()
    };
    state.places.push(place);
    saveState();
    render();
    elements.placeForm.reset();
    updateZoneRequirement();
    elements.placeName.focus();
    showStatus('Ort wurde hinzugefügt.', 'success');
  });

  elements.placeList.addEventListener('click', function (event) {
    const button = event.target.closest('button[data-action="delete-place"]');
    if (!button) {
      return;
    }
    const place = findPlace(button.dataset.id);
    if (!place) {
      return;
    }
    const routeCount = state.routes.filter(function (route) {
      return route.stopIds.includes(place.id);
    }).length;
    const message = '„' + place.name + '“ entfernen?' + (routeCount ? ' Der Ort wird auch aus ' + routeCount + ' Route(n) entfernt.' : '');
    if (!window.confirm(message)) {
      return;
    }
    state.places = state.places.filter(function (item) { return item.id !== place.id; });
    state.routes = state.routes.map(function (route) {
      return {
        id: route.id,
        name: route.name,
        stopIds: route.stopIds.filter(function (stopId) { return stopId !== place.id; })
      };
    });
    saveState();
    render();
    showStatus('Ort wurde entfernt.', 'success');
  });

  elements.routeForm.addEventListener('submit', function (event) {
    event.preventDefault();
    const route = {
      id: makeId('route'),
      name: elements.routeName.value.trim(),
      stopIds: []
    };
    state.routes.push(route);
    saveState();
    render();
    elements.routeForm.reset();
    elements.routeName.focus();
    showStatus('Route wurde angelegt. Füge jetzt Stopps hinzu.', 'success');
  });

  elements.routeList.addEventListener('click', function (event) {
    const button = event.target.closest('button[data-action]');
    if (!button) {
      return;
    }
    const route = findRoute(button.dataset.routeId || button.dataset.id);
    if (!route) {
      return;
    }

    if (button.dataset.action === 'delete-route') {
      if (!window.confirm('Route „' + route.name + '“ löschen?')) {
        return;
      }
      state.routes = state.routes.filter(function (item) { return item.id !== route.id; });
    } else if (button.dataset.action === 'move-stop') {
      const index = Number(button.dataset.index);
      const offset = Number(button.dataset.offset);
      state.routes = state.routes.map(function (item) {
        return item.id === route.id ? planner.moveRouteStop(item, index, offset) : item;
      });
    } else if (button.dataset.action === 'remove-stop') {
      const index = Number(button.dataset.index);
      state.routes = state.routes.map(function (item) {
        if (item.id !== route.id) {
          return item;
        }
        return {
          id: item.id,
          name: item.name,
          stopIds: item.stopIds.filter(function (stopId, stopIndex) { return stopIndex !== index; })
        };
      });
    } else {
      return;
    }

    saveState();
    render();
  });

  elements.routeList.addEventListener('submit', function (event) {
    const form = event.target.closest('form.add-stop');
    if (!form) {
      return;
    }
    event.preventDefault();
    const route = findRoute(form.dataset.routeId);
    const select = form.querySelector('select');
    if (!route || !select.value) {
      return;
    }
    route.stopIds.push(select.value);
    saveState();
    render();
    showStatus('Stopp wurde hinzugefügt.', 'success');
  });

  elements.exportData.addEventListener('click', function () {
    const blob = new Blob([planner.exportState(state)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'drakensang-farmplan.json';
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    showStatus('JSON-Export wurde erstellt.', 'success');
  });

  elements.importData.addEventListener('change', async function () {
    const file = elements.importData.files[0];
    if (!file) {
      return;
    }
    try {
      const imported = planner.parseState(await file.text());
      if (!window.confirm('Importierte Daten den aktuellen Stand ersetzen?')) {
        return;
      }
      state = imported;
      saveState();
      render();
      showStatus('Daten wurden importiert.', 'success');
    } catch (error) {
      showStatus(error.message || 'Import fehlgeschlagen.', 'warning');
    } finally {
      elements.importData.value = '';
    }
  });

  elements.loadExample.addEventListener('click', function () {
    if ((state.places.length || state.routes.length) && !window.confirm('Beispieldaten den aktuellen Stand ersetzen?')) {
      return;
    }
    const arrivalId = makeId('zone');
    const dungeonId = makeId('dungeon');
    const departureId = makeId('zone');
    state = {
      version: 1,
      places: [
        {
          id: arrivalId,
          kind: 'zone',
          name: 'Beispielzone – Anreise',
          zone: '',
          durationMinutes: 5,
          loot: '',
          notes: 'Nur ein Beispielsweisestopp für den Zonenwechsel.'
        },
        {
          id: dungeonId,
          kind: 'dungeon',
          name: 'Beispiel-Dungeon',
          zone: 'Beispielzone',
          durationMinutes: 25,
          loot: 'Beispielloot',
          notes: 'Keine echten Spieldaten.'
        },
        {
          id: departureId,
          kind: 'zone',
          name: 'Beispielzone – Abreise',
          zone: '',
          durationMinutes: 5,
          loot: '',
          notes: 'Nur ein Beispielsweisestopp für den Zonenwechsel.'
        }
      ],
      routes: [
        {
          id: makeId('route'),
          name: 'Beispielroute',
          stopIds: [arrivalId, dungeonId, departureId]
        }
      ]
    };
    saveState();
    render();
    showStatus('Beispieldaten wurden geladen.', 'success');
  });

  elements.resetData.addEventListener('click', function () {
    if (!window.confirm('Wirklich alle Zonen, Dungeons und Routen löschen?')) {
      return;
    }
    state = planner.createEmptyState();
    saveState();
    render();
    showStatus('Alle lokalen Daten wurden gelöscht.', 'success');
  });

  updateZoneRequirement();
  render();
})();
