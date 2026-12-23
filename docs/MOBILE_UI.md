# Mobile UI guide

## Navigation map

```
Splash ──(session check)──▶ Login ──(sign in)──▶ Main        (a valid stored session skips Login)
                                                  │
        ┌─────────────────────────────────────────┴───────────────────────────────┐
        │ Bottom tabs:  Home · Issues · Suppliers · Documents · Profile            │
        └──────────────────────────────────────────────────────────────────────────┘
        Pushed on top of the tabs:
          SupplierDetails · SupplierForm · QualityIssueDetails · QualityIssueForm
          Users · UserForm (admin) · AIAnalysis · Reports · SCAR · EightD · FAIR
          CorrectiveAction · Notifications · Settings
```

Route names are constants in `src/constants/routes.js`. Signing out — or a rejected/expired token — returns to Login
and the back button cannot return to the app afterwards.

## Screens

"Real" screens read and write the FastAPI/PostgreSQL backend; "mock" screens show sample data for a later phase.

| Screen | Data | What it shows |
| --- | --- | --- |
| Splash | – | Logo and a loading indicator while the stored session is checked (minimum display time, no flash) |
| Login | real | Email + password with validation, show/hide password, server errors, "session expired" banner, Backend Status, and a link to Registration |
| Registration | real | Name, email, password, confirmation, user type, supplier when required, prototype verification code. Returns to Login |
| Home (Dashboard) | real | Greeting, 7 stat cards (suppliers, active suppliers, open, under review, critical, pending actions, closed) that open the Suppliers list or the matching filtered Issues list, recent issues, role-gated quick actions, Backend Status |
| Issues | real | Search, severity + status filters, server-side pagination, pull-to-refresh, "New issue" for roles that can create |
| Issue Details | real | All issue fields, supplier, assignee, audit info, a **Workflow** card (allowed status buttons, engineer picker) shown only when the backend says the user may use it, Edit button, links to later-phase report screens |
| Issue Form | real | Create / edit with field-level validation and server errors; dates typed as `YYYY-MM-DD` |
| Suppliers | real | Search + status filter, supplier cards with quality rating ("Not rated" when empty), "Add supplier" for managers |
| Supplier Details | real | Contact info, rating, issue counts, recent issues; Edit / Activate / Deactivate / Suspend for managers |
| Supplier Form | real | Create / edit supplier |
| Users (admin) | real | Search + role filter, user cards, create, edit, activate / deactivate |
| User Form (admin) | real | Create / edit; a supplier picker appears only for the Supplier User role |
| Profile | real | Name, role, e-mail, phone, supplier, last login; User Management (admin only); Logout |
| Settings | mixed | Backend Status, notification toggles, Language, Theme (UI-only), About, Logout |
| Documents | mock | Categories, list, Upload → "Document upload will be enabled in Phase 3." |
| Notifications | mock | List with read/unread state |
| AI Analysis | placeholder | Explains analysis arrives in Phase 4 (no fake output) |
| SCAR / 8D / FAIR | mock | Report forms pre-filled from the linked issue, AI-draft sections marked pending |
| Corrective Actions | mock | Action tracker UI |
| Reports | placeholder | Hub for choosing which report to create |

Anything that needs a later phase uses `showComingSoon(feature, phase)` instead of simulating a result.

### Who sees what

| Control | Admin | Manager | Engineer | Supplier User |
| --- | :-: | :-: | :-: | :-: |
| Dashboard / Suppliers / Issues lists | all | all | all | own supplier only |
| Add / edit supplier, change supplier status | ✓ | ✓ | – | – |
| New issue | ✓ | ✓ | ✓ | – |
| Edit issue / change status | ✓ | ✓ | assigned only | – |
| Assign engineer | ✓ | ✓ | – | – |
| User Management | ✓ | – | – | – |

The app decides what to *show*; the backend decides what is *allowed* (a hidden control is never the only protection).

## Design system

Industrial / enterprise look: restrained blue, light grey backgrounds, white cards with thin borders, clear status colours.

**Colours** (`constants/colors.js`)

| Token | Value | Use |
| --- | --- | --- |
| `primary` | `#0B4F9F` | Headers, primary buttons, links, active tab |
| `primaryDark` / `primaryLight` | `#083B78` / `#E7EFF9` | Pressed state / tinted backgrounds |
| `background` / `surface` | `#F2F4F7` / `#FFFFFF` | Screen / cards |
| `textPrimary` / `textSecondary` / `textMuted` | `#18222E` / `#556170` / `#7B8594` | Text hierarchy |
| `success` `warning` `orange` `error` `info` `neutral` | see file | Status, each with a `*Light` background |

`tones` pairs a foreground and tinted background for each status colour and is what badges, icon chips and
banners use.

**Status mapping** (`constants/status.js`; keys are the exact strings the backend uses)

| Severity | Tone | Issue status | Tone | Supplier status | Tone |
| --- | --- | --- | --- | --- | --- |
| Low | info | Open | info | Active | success |
| Medium | warning | Under Review | warning | Inactive | neutral |
| High | orange | Containment | orange | Suspended | error |
| Critical | error | Corrective Action | primary | | |
| | | Verification | primary | | |
| | | Closed | success | | |
| | | Rejected | neutral | | |

**Rules**

- No hard-coded colours, font sizes or spacing in screens — use `colors`, `typography`, `layout`.
- Text always goes through `AppText` (font scaling capped at 1.3×).
- Touch targets default to 48 dp (`layout.touchTarget`; compact buttons are 40 dp). Long lists (issues, suppliers,
  documents, notifications) use `FlatList`. Layouts are flex-based so they fit common Android widths (360–412 dp).
- Every data screen supports loading (`LoadingView`), error with retry (`ErrorView`) and empty (`EmptyState`) states; list screens support pull-to-refresh.

## Reusable components

`AppButton`, `AppInput`, `AppCard`, `AppText`, `StatusBadge`, `SectionHeader`, `EmptyState`, `LoadingView`, `ErrorView`,
`ScreenContainer`, `SearchBar`, `FilterChips`, `SelectField` (bottom-sheet picker), `SummaryCard`, `IssueCard`,
`SupplierCard`, `UserCard`, `DocumentCard`, `InfoRow`, `IconBadge`, `NoticeBanner`, `ReportSection`, `AIDraftBanner`,
`LinkedIssueCard`, `BackendStatus`.
