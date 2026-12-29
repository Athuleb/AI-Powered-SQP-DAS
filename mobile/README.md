# Mobile — React Native (Expo)

JavaScript (no TypeScript) app built with Expo SDK 57, React Navigation 7, Axios and `expo-secure-store`.
Expo's managed workflow means no Android Studio or Xcode is needed to run it in Expo Go.

The app talks to the real FastAPI backend (`../backend`) and PostgreSQL. **Start the backend first**
(see the root [README](../README.md)); without it the app shows
"Unable to connect to server. Please check your network connection."

## Run

```bash
npm install
cp .env.example .env     # optional
npm start                # Expo dev server: press `a` for Android, or scan the QR with Expo Go
```

Other scripts: `npm run android`, `npm run ios`, `npm run lint`,
`npm run lint:fix`, `npm run format`, `npm run format:check`. Restart with `npm start -- --clear` after editing `.env`.

The app opens on Login when there is no valid session. Use **Create an account** to register.
The prototype verification code is entered on that screen and checked by the API (default `34567`).
See the root README for the first administrator and for removing old demo logins.

## Environment (`.env`, `EXPO_PUBLIC_*` only)

| Variable               | Default     | Description                                                          |
| ---------------------- | ----------- | -------------------------------------------------------------------- |
| `EXPO_PUBLIC_API_URL`  | auto-detect | Backend base URL **without** `/api`, e.g. `http://192.168.1.20:8000` |
| `EXPO_PUBLIC_API_PORT` | `8000`      | Port used by auto-detection                                          |

Local URL order: `EXPO_PUBLIC_API_URL` → Expo dev-server host (physical device on the same Wi-Fi) →
`10.0.2.2` (Android emulator) → `localhost` (iOS simulator). The app then checks `GET /api/health` on
that local URL first and falls back to `https://ai-powered-sqp-das.onrender.com` when local is unavailable.
For a phone, start the backend with `uvicorn app.main:app --host 0.0.0.0` so it is reachable over the network.

`EXPO_PUBLIC_*` values are compiled into the app bundle and are visible to anyone who has the app, so never put
secrets in them. The app has no secrets: the JWT secret lives only on the server.

## Source layout (`src/`)

```
components/    Reusable UI: AppButton, AppInput, AppCard, StatusBadge, SelectField, SearchBar, FilterChips,
               IssueCard, SupplierCard, UserCard, EmptyState, LoadingView, ErrorView, BackendStatus, …
constants/     colors, typography, layout, config, status (labels/tones, roles), routes
context/       AuthContext: user, token, isLoading, sessionNotice, login / logout / restoreSession
hooks/         useAsync, usePagedQuery, useDebouncedValue, useReloadOnFocus, useFormState, useBackendStatus
navigation/    AppNavigator (Splash → Auth | Main), AuthNavigator, MainNavigator (stack), TabNavigator
screens/       One folder per feature (Login, Dashboard, Suppliers, QualityIssues, Users, Profile, Settings,
               and the later-phase Documents, AIAnalysis, SCAR, EightD, FAIR, CorrectiveActions, …)
services/      api.js (Axios client, interceptors, ApiError), authService.js, tokenStorage.js, dataService.js
utils/         permissions (UI gating), validators, formatters, comingSoon, mockData (later-phase screens only)
assets/        App icons
```

## Authentication

- `authService.login` calls `POST /api/auth/login`, stores the JWT with `expo-secure-store` (Keychain / Keystore)
  and sets it on the Axios instance. If secure storage is unavailable the token lives in memory only
  (you sign in again on restart) — it is never written to insecure storage.
- On launch, `AuthContext.restoreSession` reads the token and calls `GET /api/auth/me`. Valid → Main;
  missing / rejected / expired → Login. If the server simply cannot be reached the token is **kept** and the
  app shows the connection error (so a flaky network does not log you out).
- A request interceptor adds `Authorization: Bearer <token>`. A `401` on a request that carried the current token
  clears the session and returns to Login with a "session expired" message.
- Logout clears the stored token and in-memory user.
- The user profile and role are never trusted from storage: they come from `/auth/me` every launch.

## How data flows

`Screen → useAsync / usePagedQuery → dataService → api.js → FastAPI`

- All HTTP goes through the one Axios instance in `services/api.js`. Failures become an `ApiError` with a `type`
  (network, timeout, server, not_found, invalid_response, unauthorized, forbidden, conflict, validation) and a
  user-facing message, so screens never handle raw Axios errors. Server 5xx messages are generic.
- Lists use server-side search, filters and pagination; search is debounced. Lists refresh when you return from a
  form (`useReloadOnFocus`) and support pull-to-refresh.
- Every data screen renders loading, error (with _Try again_) and empty states.
- Buttons shown depend on the user's role (`utils/permissions.js`) and, for issues, on the `permissions` /
  `allowedStatuses` the backend returns. This is UI convenience only; the backend enforces every rule.
- Colours, spacing, radii and type scales live in `constants/`. The primary colour is `#0B4F9F`.

## Still mock (later phases)

Documents and Notifications use sample data (`utils/mockData.js`). Upload, AI analysis and report generation
actions show "Coming in Phase N" rather than simulating results. Settings toggles, language and theme are UI-only.

## Known limitations

- Verified against the real backend through a temporary react-native-web browser preview and by compiling the
  Android bundle; not yet exercised on a physical device or emulator. `Alert`-based confirmations (status change,
  logout, deactivate) do not display on react-native-web, so they still need on-device testing.
- Dates are typed as `YYYY-MM-DD`; there is no date picker.
- No self-registration screen (admins create accounts), no password change / reset.
