# Environment record

Recorded 2027-01-01 while setting up Milestone A1.

## App under test (not part of this repository)

- Repository: `https://github.com/testsmith-io/practice-software-testing.git`
- Pinned commit: `ad841089801f45233bc37338763f497362388e9c` (2026-12-27)
- `SPRINT`: `sprint5` (app reports version `5.0` from `GET /status`)
- Local clone path used during development: `../practice-software-testing` (outside this repo)

## Images

| Service | Image | Digest / ID |
|---|---|---|
| laravel-api | `testsmith/practice-software-testing-sprint5-api` | `sha256:881cb7ecd76477994728648c0c16f6e9d2beed0f0217734843a32a7bb92553f0` |
| angular-ui | `testsmith/practice-software-testing-sprint5-ui` | `sha256:f907d8daae32dc90ba900e964928d00bf0aabfab7067eaeeaa49f5a0f70c52e6` |
| mariadb | `yobasystems/alpine-mariadb:10.6.11` | `sha256:8bb25ca2d68c81118fcf745959560de2f316a178abf9decc8bb5b6f86c929084` |
| web (local build) | `local/practice-software-testing-web:local` | image ID `sha256:a8d23b9f8ae34244362eea5fabd297510d9c262d771028e1102f413620b92b0e` |
| cron (local build) | `local/practice-software-testing-cron:local` | image ID `sha256:6c67ac9263bde7d1d139658cd230b582350e8442b86b92b59e1f9fec8c284ad5` |

## Deviations from the handoff document

1. **Host port 3306 is already in use** by a MySQL server on the Windows host (visible
   through WSL mirrored networking). MariaDB is published on host port **3307** via an
   untracked `docker-compose.local.yml` created by `scripts/start_app.sh`. Container
   networking still uses 3306, so the app is unaffected; tests connect to `127.0.0.1:3307`.
2. **Published `web` and `cron` images are arm64-only** and fail on this amd64 host with
   `exec /docker-entrypoint.sh: exec format error`. The start script builds equivalent
   amd64 images from the pinned source commit's `_docker/web.docker` and
   `_docker/cron/Dockerfile` and tags them `local/...:local`.
3. `DISABLE_LOGGING` is exported as `false` by the start script to silence a compose
   warning; app behaviour is unchanged.

Everything else follows the handoff commands:

```bash
docker compose -f docker-compose.prod.yml up -d --pull missing
docker compose -f docker-compose.prod.yml exec -T laravel-api php artisan migrate:fresh --seed
```

## Verified live behaviour (used for the smoke tests)

- `GET http://localhost:8091/status` → `200`, `{"version":"5.0", ...}`.
- `POST /users/login` with the seeded customer (`customer@practicesoftwaretesting.com` /
  `welcome01`) → `200` with `access_token`, `token_type: "bearer"`, `expires_in: 300`.
- `GET /users/me` with that bearer token → `200`, returns Jane Doe's profile.
- UI: `http://localhost:4200/auth/login` has `data-test` hooks `login-form`, `email`,
  `password`, `login-submit`; successful login lands on `/account` and shows
  `nav-menu` with `Jane Doe` while `nav-sign-in` disappears.
- DB: `users` table contains the seeded customer (`role = user`); `products` has 53 rows.
- OpenAPI spec: `GET http://localhost:8091/docs?api-docs.json` → OpenAPI `3.2.0`,
  title `Toolshop API`, version `5.0.0`, 57 paths.
