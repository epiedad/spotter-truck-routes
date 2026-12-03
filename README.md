# Spotter

Spotter compares truck routes by the weather the truck will actually meet. Enter an origin, a destination, a departure time, and a load weight. The app asks a truck router for up to three routes, samples the forecast along each one, and recommends a route.

## Run it locally

Python 3.13 and Node 20 or newer.

```bash
python3.13 -m venv .venv
.venv/bin/pip install -r backend/requirements-dev.txt
npm install --prefix frontend
```

In one terminal:

```bash
make api
```

In another:

```bash
make web
```

Open http://127.0.0.1:5173.

```bash
make test
```

## How a recommendation is made

Routing uses the public [Valhalla](https://valhalla.openstreetmap.de/) truck profile. The load weight is sent as the truck weight in metric tons, so heavier loads can be kept off restricted roads. Set `VALHALLA_URL` to point at another Valhalla server.

Place search uses [Photon](https://photon.komoot.io/) so the origin and destination fields stay responsive while typing. Weather comes from [Open-Meteo](https://open-meteo.com/): sustained wind in mph, hourly precipitation, and hourly snowfall. Gusts are not used. The forecast hour that contains the truck’s arrival is the hour that counts, because those values are totals for that clock hour.

Arrival time assumes a steady speed along the drawn path. At a checkpoint halfway along a 10-hour route, the arrival is departure plus 5 hours.

Samples are taken every 10, 25, or 50 miles, always including the start and the destination. A segment between two samples takes the worse of the two risks, and that risk is counted for the segment’s miles.

Wind, rain, and snow are scored separately. The checkpoint risk is the worst of the three.

| | Low | Moderate | High | Severe | No travel |
| --- | --- | --- | --- | --- | --- |
| Wind (mph) | <25 | 25–34 | 35–44 | 45–54 | ≥55 |
| Rain (in/hr) | <0.10 | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | >1.00 |
| Snow (in/hr) | <0.5 | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | >3.0 |

34.9 mph is still moderate, and 35 mph is high. For rain and snow, a value exactly on a shared boundary takes the more severe band. Rain at 1.00 in/hr and snow at 3.0 in/hr stay severe.

Load changes only wind, and only upward:

- 55 mph or more is no-travel for every load.
- 45 mph or more with a load over 30,000 lb is no-travel.
- 35 mph or more with a load over 40,000 lb is severe.

If an hour has snowfall, that hour is scored as snow and not also as rain, so one storm is not counted twice.

Routes are ordered by:

1. Fewest no-travel miles. No-travel is ranked ahead of severe because a route the truck should not drive is worse than a severe one.
2. Fewest severe miles.
3. Fewest high miles.
4. Lowest mile-weighted average risk. Low is 1 and no-travel is 5.
5. Shortest travel time.

The map draws each segment in its risk color. The base map uses Esri’s World Street Map tiles (OpenStreetMap’s public tile servers often return 403 for hosted apps). The heatmap is a corridor around the routes, colored for the selected hour from departure through 48 hours. Moving the slider does not call the server again. That clock-hour view is separate from the route score, which follows the truck’s ETA.

## Deploy on Fly.io

The image builds the React app and serves it from Django. Frankfurt is the default region because the public truck router is in Europe. Change `primary_region` in `fly.toml` if you want a different one.

```bash
flyctl auth login
flyctl apps create spotter-truck-routes
flyctl secrets set DJANGO_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
flyctl deploy
```

If that app name is taken, change `app` in `fly.toml` and create the new name. The app listens on port 8080 and reports health at `/api/health`.

## Walkthrough

A five to ten minute recording should plan one trip, explain why the recommended route won, open a checkpoint, and scrub the 48-hour slider.
