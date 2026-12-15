# Lakelink Fiber — Design Specifications (BINDING)

**Owner:** @designer · **Assembled by:** @app-developer (BUG-DW-209, per P404-DESIGN-CONSOLIDATE-APP-SPECS-R234 ruling R1-R6) · **Date:** 2026-12-15 · **Status:** BINDING  
**Purpose:** Single home for the six former `apps/*` design specs. Each Part below is the former spec copied verbatim; the only edits are a one-level heading demotion (so this file has one H1) and the sibling-file pointers in the Part 2/5/6 header lines, which now name Parts.  
**Binding note:** Every rule in every Part stays binding exactly as before. Legacy spec IDs are kept in the Part headings and every § number is unchanged, so citations such as `V4-KPI-COPY-SPEC §7.5` or `BRAND-GUIDE §11.1` still resolve (read them as "Part <n>, §x").  
**Precedence:** If a future edit makes colour values disagree, BRAND-GUIDE §2/§11 (Part 1) wins.  
**Verbatim guard:** Part 4 §7.5 copy is mirrored in `notebooks/da_v4_candidate_writers.ipynb` and must stay byte-identical; do not edit it without @designer sign-off.

## Part index

* Part 1: BRAND-GUIDE — Brand guide: palette, typography, iconography, forbidden terms
* Part 2: design-system — Design system: tokens, components, patterns
* Part 3: UX-DESIGN-SPEC — Binding UX design specification (scorecard + action queue)
* Part 4: V4-KPI-COPY-SPEC — V4 KPI copy and UI spec
* Part 5: HAZARD-VIS-SPEC — Hazard visualization UX specification
* Part 6: TOPOLOGY-VIS-SPEC — Network topology visualization UX specification

---

## Part 1: BRAND-GUIDE

<!-- Former file: apps/BRAND-GUIDE.md (verbatim; headings demoted one level) -->

## Lakelink Fiber — Brand Guide
### Provable Resilience Intelligence Project

**Author:** @designer · **Date:** 2026-10-20 · **Status:** BINDING  
**Scope:** All project assets — apps, dashboards, notebooks, Genie spaces, metric views, documentation  
**CEO Directive:** Never use "Lumen" or "Lumen Technologies". All assets use **"Lakelink Fiber"**.

---

### 1. Brand Identity

**Company:** Lakelink Fiber  
**Tagline:** Provable Resilience Intelligence  
**Voice:** Technical, confident, precise. Data-driven, not aspirational. Use concrete metrics over vague assurances.

---

### 2. Color System

#### 2.1 Primary Palette

| Swatch | Name | Hex | CSS Variable | Usage |
| --- | --- | --- | --- | --- |
| 🟢 | Dark Teal | `#006272` | `--lf-dark-teal` | Primary brand. Headers, nav, buttons, link text, headings |
| ⬜ | Platinum | `#E8E8E8` | `--lf-platinum` | Backgrounds, card surfaces, dividers, stripe rows |
| ⬛ | Iron | `#4D4D4D` | `--lf-iron` | Body text, secondary labels, captions |
| 🟠 | Accent Orange | `#F26522` | `--lf-accent-orange` | Alerts, critical badges, CTAs. **Large text/icons only on white** |
| ⬜ | White | `#FFFFFF` | `--lf-white` | Text on dark backgrounds, card backgrounds |

#### 2.2 Extended Teal Ramp

| Name | Hex | CSS Variable | Usage |
| --- | --- | --- | --- |
| Teal Light | `#00839A` | `--lf-dark-teal-light` | Hover states, secondary accents |
| Teal Dark | `#004D5A` | `--lf-dark-teal-hover` | Active/pressed states, depth |

#### 2.3 Risk / Severity Palette

| Severity | Hex | CSS Variable | Background Tint |
| --- | --- | --- | --- |
| Critical | `#D32F2F` | `--lf-risk-red` | `#FEE2E2` |
| High | `#F26522` | `--lf-accent-orange` | `#FFEDD5` |
| Medium | `#F9A825` | `--lf-risk-amber` | `#FEF3C7` |
| Low / Healthy | `#2E7D32` | `--lf-risk-green` | `#DCFCE7` |

#### 2.4 Resilience Score Gradient

| Rating | Hex | CSS Variable | Score Range |
| --- | --- | --- | --- |
| Excellent | `#2E7D32` | `--score-excellent` | ≥ 85 |
| Good | `#65A30D` | `--score-good` | 70–84 |
| Fair | `#F9A825` | `--score-fair` | 55–69 |
| Poor | `#EA580C` | `--score-poor` | 40–54 |
| Failing | `#D32F2F` | `--score-failing` | < 40 |

#### 2.5 Path Diversity Ratings

| Grade | Color | Description |
| --- | --- | --- |
| A | `#16A34A` | Fully diverse — no shared conduit, SRLG, or site risk |
| B | `#65A30D` | Diverse with minor shared infrastructure |
| C | `#D97706` | Partial diversity — some shared risk |
| D | `#EA580C` | Poor diversity — significant shared risk |
| F | `#DC2626` | No diversity — single path or critical SRLG overlap |

#### 2.6 Contrast Requirements (WCAG 2.1 AA)

| Pairing | Ratio | Verdict |
| --- | --- | --- |
| Dark Teal on White | 7.14:1 | ✅ AAA |
| Iron on White | 7.75:1 | ✅ AAA |
| White on Dark Teal | 7.14:1 | ✅ AAA |
| Orange on White | 3.07:1 | ⚠️ Large text only (≥18pt bold or ≥24pt) |
| Critical Red on White | 5.73:1 | ✅ AA |
| Healthy Green on White | 5.92:1 | ✅ AA |

**Rules:**
* Orange `#F26522` MUST NOT be used for normal-size text on white
* Always pair color with a secondary cue (icon, pattern, text label) — never rely on color alone
* All interactive elements need visible focus ring (2px solid dark-teal, 2px offset)

---

### 3. Typography

| Role | Font | Weight | Size | Line Height | Color |
| --- | --- | --- | --- | --- | --- |
| H1 (page title) | Inter | 700 | 28px | 1.3 | Dark Teal |
| H2 (section) | Inter | 600 | 22px | 1.35 | Dark Teal |
| H3 (card title) | Inter | 600 | 18px | 1.4 | Iron |
| Body | Inter | 400 | 14px | 1.5 | Iron |
| Caption / Label | Inter | 500 | 12px | 1.4 | Iron @ 80% opacity |
| Monospace (IDs, codes) | JetBrains Mono | 400 | 13px | 1.4 | Iron |

**Font stack:** `'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif`  
**Mono stack:** `'JetBrains Mono', 'Fira Code', monospace`

---

### 4. Spacing & Layout

**Base unit:** 4px

| Token | Value | CSS Variable |
| --- | --- | --- |
| xs | 4px | `--space-xs` |
| sm | 8px | `--space-sm` |
| md | 16px | `--space-md` |
| lg | 24px | `--space-lg` |
| xl | 32px | `--space-xl` |
| xxl | 48px | `--space-xxl` |

**Border Radius:** `--radius: 8px` (cards, buttons, badges)  
**Container:** max-width 1400px, centered  
**Header:** 56px height, sticky, dark-teal background  

---

### 5. Elevation

| Level | Shadow | Usage |
| --- | --- | --- |
| Card | `0 1px 3px rgba(0,0,0,0.08)` | KPI cards, data tables |
| Dropdown | `0 4px 12px rgba(0,0,0,0.12)` | Menus, popovers |
| Modal | `0 8px 24px rgba(0,0,0,0.16)` | Dialogs, overlays |

---

### 6. Iconography

**Library:** Lucide React  
**Stroke:** 1.5px  
**Size:** 16px inline, 20px in buttons, 24px standalone  
**Color:** Inherit from parent text color

---

### 7. Component Patterns

#### KPI Cards
* Left border: 4px, colored by severity/score
* Background: white on platinum page background
* Structure: label (caption) → value (H2 size, teal) → optional trend delta

#### Data Tables
* Sticky header: dark-teal background, white text, uppercase 12px labels
* Alternating rows: white / platinum
* Hover: teal at 5% opacity
* Sortable: visible ▲/▼ indicator

#### Badges
* Pill shape (border-radius: 12px)
* Tinted background + saturated text (see §2.3)
* Uppercase, 12px, 600 weight

#### Buttons
* Primary: dark-teal fill, white text
* Outline: transparent fill, teal border + text
* Danger: critical-red fill, white text
* Minimum touch target: 44×44px on mobile

---

### 8. Dashboard Applications

Dashboards built in AI/BI use the same color system:
* Header markdown: reference Lakelink Fiber, use `#006272` for emphasis
* Chart palette: `#006272` → `#F26522` → `#16A34A` → `#6B7280` → `#00839A`
* KPI counters: teal for positive, red for critical
* Every dashboard MUST embed a Genie agent (CEO semantic modeling mandate)

---

### 9. Naming Conventions

| Asset | Pattern | Example |
| --- | --- | --- |
| CSS variables | `--lf-{semantic-name}` | `--lf-dark-teal`, `--lf-accent-orange` |
| CSS classes | lowercase kebab-case | `.kpi-card`, `.data-table` |
| React components | PascalCase | `ScorecardHeader`, `ServiceTable` |
| API endpoints | `/api/{resource}` | `/api/scores`, `/api/actions` |
| Dashboard title | "Lakelink Fiber — {Subtitle}" | "Lakelink Fiber — Provable Resilience Scorecard" |
| Genie space | "{Audience} Resilience Intelligence" | "Service Assurance Resilience Intelligence" |

---

### 10. Forbidden Terms

Per CEO branding mandate, the following MUST NEVER appear in any produced asset:

| Forbidden | Replacement |
| --- | --- |
| Lumen | Lakelink Fiber |
| Lumen Technologies | Lakelink Fiber |
| lumen (in variable names) | lf or lakelink |
| --lf-lumen-* | --lf-accent-* or --lf-{semantic} |

---

### 11. Accessible Text Colors (§2.7)

**Added 2026-10-20 Session 5** — All computed ratios verified against WCAG 2.1 AA (≥4.5:1 normal text).

#### 11.1 Badge Severity Text (dark-on-tinted)

The raw risk colors from §2.3 fail WCAG AA when used as small text on their tinted backgrounds.
Use these darker variants for badge text (12px/600 weight):

| Badge | Text Hex | CSS Variable | Background | Ratio |
| --- | --- | --- | --- | --- |
| Critical | `#991B1B` | `--lf-risk-red-dark` | `#FEE2E2` | 6.80:1 ✅ |
| High | `#9A3412` | `--lf-risk-orange-dark` | `#FFEDD5` | 6.38:1 ✅ |
| Medium | `#92400E` | `--lf-risk-amber-dark` | `#FEF3C7` | 6.37:1 ✅ |
| Low | `#166534` | (existing `--lf-risk-green` works) | `#DCFCE7` | 6.49:1 ✅ |

#### 11.2 Path Diversity Rating Pills (tinted pattern)

Switch from solid-bg + white-text to tinted-bg + dark-text for WCAG compliance:

| Grade | Text Hex | Background Hex | Ratio |
| --- | --- | --- | --- |
| A | `#166534` | `#DCFCE7` | 6.49:1 ✅ |
| B | `#3F6212` | `#ECFCCB` | 6.52:1 ✅ |
| C | `#92400E` | `#FEF3C7` | 6.37:1 ✅ |
| D | `#9A3412` | `#FFEDD5` | 6.38:1 ✅ |
| F | `#991B1B` | `#FEE2E2` | 6.80:1 ✅ |

#### 11.3 Hazard Type Badge Colors (HAZARD-VIS-SPEC §2)

**Added 2026-10-21 Session 10** — 5 hazard types with tinted-bg + dark-text badges.

| Hazard Type | Text Hex | Background Hex | Ratio |
| --- | --- | --- | --- |
| Severe Weather | `#7C2D12` | `#FFF7ED` | 8.83:1 ✅ AAA |
| Earthquake | `#581C87` | `#FAF5FF` | 10.14:1 ✅ AAA |
| Flood | `#1E3A5F` | `#EFF6FF` | 10.57:1 ✅ AAA |
| Wildfire | `#991B1B` | `#FEF2F2` | 7.60:1 ✅ AAA |
| Dig Ticket | `#854D0E` | `#FEFCE8` | 6.62:1 ✅ AA |

CSS tokens: `--lf-hazard-weather: #B45309`, `--lf-hazard-earthquake: #7C3AED`, `--lf-hazard-flood: #2563EB`, `--lf-hazard-wildfire: #DC2626`, `--lf-hazard-dig: #CA8A04`

#### 11.4 Brand Accent on Dark Header

Orange `#F26522` on dark-teal `#006272` = 2.23:1 — **fails ALL WCAG levels**.
Use one of these for the `.brand-accent` text on the dark-teal header:

| Option | Hex | Ratio | Notes |
| --- | --- | --- | --- |
| **Recommended:** Warm light orange | `#FFCC80` | 4.75:1 ✅ AA | Retains orange brand warmth |
| Safe fallback: White | `#FFFFFF` | 7.02:1 ✅ AAA | Maximum contrast |
| Alternative: Platinum | `#E8E8E8` | 5.73:1 ✅ AA | Subtle differentiation |

---

*This brand guide is a living document. @designer reviews are authoritative — deviations require written @designer approval.*

---

## Part 2: design-system

<!-- Former file: apps/design-system.md (verbatim; headings demoted one level) -->

## Lakelink Fiber Design System

**Project:** Provable Resilience Intelligence  
**Author:** @designer  
**Created:** 2026-10-23  
**Status:** BINDING — All new UI work must follow these patterns.  
**CEO Directive:** Never use "Lumen" or "Lumen Technologies". All assets use **"Lakelink Fiber"**.  
**Source of truth:** `lakelink-theme.css` (1244 lines) + this document.  
**Companion:** Part 1 BRAND-GUIDE (color ratios, forbidden terms), Part 3 UX-DESIGN-SPEC, Part 6 TOPOLOGY-VIS-SPEC, Part 5 HAZARD-VIS-SPEC (all in this file).

---

### 1. Brand Identity

| Property | Value |
| --- | --- |
| Company | Lakelink Fiber |
| Product | Provable Resilience Intelligence |
| Voice | Technical, confident, precise. Data-driven, not aspirational. Concrete metrics over vague assurances. |
| Page title pattern | `{Route Name} \| Lakelink Fiber` |
| Dashboard title pattern | `Lakelink Fiber — {Subtitle}` |
| Genie space pattern | `{Audience} Resilience Intelligence` |

---

### 2. Color Tokens

All colors are defined as CSS custom properties on `:root` in `lakelink-theme.css`.

#### 2.1 Primary Palette

| Name | Hex | Token | Usage | WCAG on White |
| --- | --- | --- | --- | --- |
| Dark Teal | `#006272` | `--lf-dark-teal` | Headers, nav, buttons, links, headings, focus rings | 7.14:1 AAA |
| Platinum | `#E8E8E8` | `--lf-platinum` | Page background, stripe rows, dividers | — |
| Iron | `#4D4D4D` | `--lf-iron` | Body text, labels, captions | 7.75:1 AAA |
| Accent Orange | `#F26522` | `--lf-accent-orange` | Alerts, critical badges, CTAs | 3.07:1 ⚠️ Large text only |
| White | `#FFFFFF` | `--lf-white` | Text on dark-teal, card backgrounds | — |

#### 2.2 Extended Teal Ramp

| Name | Hex | Token | Usage |
| --- | --- | --- | --- |
| Teal Light | `#00839A` | `--lf-dark-teal-light` | Hover states, secondary accents |
| Teal Hover | `#004D5A` | `--lf-dark-teal-hover` | Active/pressed states |
| Warm Gold | `#FFCC80` | `--lf-accent-warm-gold` | Brand accent on dark-teal header (4.75:1 AA) |

#### 2.3 Risk / Severity Palette

| Severity | Hex | Token | Tinted BG | Dark Text |
| --- | --- | --- | --- | --- |
| Critical | `#D32F2F` | `--lf-risk-red` | `#FEE2E2` | `#991B1B` (6.80:1) |
| High | `#F26522` | `--lf-accent-orange` | `#FFEDD5` | `#9A3412` (6.38:1) |
| Medium | `#F9A825` | `--lf-risk-amber` | `#FEF3C7` | `#92400E` (6.37:1) |
| Low | `#2E7D32` | `--lf-risk-green` | `#DCFCE7` | `#166534` (6.49:1) |

#### 2.4 Resilience Score Gradient

| Rating | Range | Token | Hex |
| --- | --- | --- | --- |
| Excellent | ≥ 85 | `--score-excellent` | `#2E7D32` |
| Good | 70–84 | `--score-good` | `#65A30D` |
| Fair | 55–69 | `--score-fair` | `#F9A825` |
| Poor | 40–54 | `--score-poor` | `#EA580C` |
| Failing | < 40 | `--score-failing` | `#D32F2F` |

#### 2.5 Path Diversity Ratings

| Grade | Text | Background | Ratio |
| --- | --- | --- | --- |
| A | `#166534` | `#DCFCE7` | 6.49:1 |
| B | `#3F6212` | `#ECFCCB` | 6.52:1 |
| C | `#92400E` | `#FEF3C7` | 6.37:1 |
| D | `#9A3412` | `#FFEDD5` | 6.38:1 |
| F | `#991B1B` | `#FEE2E2` | 6.80:1 |

#### 2.6 Hazard Type Colors

| Type | Text | Background | Ratio |
| --- | --- | --- | --- |
| Severe Weather | `#7C2D12` | `#FFF7ED` | 8.83:1 AAA |
| Earthquake | `#581C87` | `#FAF5FF` | 10.14:1 AAA |
| Flood | `#1E3A5F` | `#EFF6FF` | 10.57:1 AAA |
| Wildfire | `#991B1B` | `#FEF2F2` | 7.60:1 AAA |
| Dig Ticket | `#854D0E` | `#FEFCE8` | 6.62:1 AA |

#### 2.7 Diversity Status (Topology)

| Status | Hex | Token |
| --- | --- | --- |
| Full | `#16A34A` | `--lf-diversity-full` |
| Partial | `#D97706` | `--lf-diversity-partial` |
| Single | `#DC2626` | `--lf-diversity-single` |
| Unknown | `#9CA3AF` | `--lf-diversity-unknown` |

#### 2.8 Dashboard Chart Palette (AI/BI)

Sequential order: `#006272` → `#F26522` → `#16A34A` → `#6B7280` → `#00839A`

---

### 3. Typography

#### 3.1 Font Stacks

| Role | Token | Stack |
| --- | --- | --- |
| Primary | `--font-primary` | `'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif` |
| Monospace | `--font-mono` | `'JetBrains Mono', 'Fira Code', monospace` |

#### 3.2 Type Scale

| Role | Font | Weight | Size | Line Height | Color |
| --- | --- | --- | --- | --- | --- |
| H1 (page title) | Inter | 700 | 28px | 1.3 | `--lf-dark-teal` |
| H2 (section) | Inter | 600 | 22px | 1.35 | `--lf-dark-teal` |
| H3 (card/panel title) | Inter | 600 | 18px | 1.4 | `--lf-iron` |
| Body | Inter | 400 | 14px | 1.5 | `--lf-iron` |
| Caption / Label | Inter | 500 | 12px | 1.4 | `--lf-iron` @ 80% |
| Monospace (IDs, codes) | JetBrains Mono | 400 | 13px | 1.4 | `--lf-iron` |
| KPI label | Inter | 500 | 12px | 1.4 | `--lf-iron` @ 80%, uppercase, 0.05em tracking |
| KPI value | Inter | 600 | 22px | 1.35 | `--lf-dark-teal` |
| Header brand | Inter | 700 | 18px (15px mobile) | 1.3 | `--lf-accent-warm-gold` |

#### 3.3 Responsive Adjustments

| Element | Desktop | Mobile (<768px) |
| --- | --- | --- |
| Header h1 / brand-accent | 18px | 15px |
| Section header h2 | 22px | 18px |

---

### 4. Spacing Scale

**Base unit:** 4px

| Token | Value | Common Use |
| --- | --- | --- |
| `--space-xs` | 4px | Tight gaps, label margins |
| `--space-sm` | 8px | Inner padding, button gaps |
| `--space-md` | 16px | Card padding, section gaps |
| `--space-lg` | 24px | Page padding, section margins |
| `--space-xl` | 32px | Large separations |
| `--space-xxl` | 48px | Empty-state padding |

---

### 5. Elevation (Shadows)

| Level | Token | CSS | Usage |
| --- | --- | --- | --- |
| Card | `--shadow-card` | `0 1px 3px rgba(0,0,0,0.08)` | KPI cards, data tables, legends |
| Dropdown | `--shadow-dropdown` | `0 4px 12px rgba(0,0,0,0.12)` | Header, menus, popovers, toasts |
| Modal | `--shadow-modal` | `0 8px 24px rgba(0,0,0,0.16)` | Detail panels, dialogs |

---

### 6. Border Radius

| Token | Value | Usage |
| --- | --- | --- |
| `--radius-sm` | 4px | Buttons, tabs, inputs, small UI |
| `--radius-md` | 8px | Cards, tables, panels, canvas wraps |
| `--radius-lg` | 16px | Data-source badge |
| `--radius-full` | 9999px | Badges (pill shape), rating pills |

---

### 7. Layout

| Token / Value | Usage |
| --- | --- |
| `--sidebar-width: 240px` | Reserved for sidebar (future use) |
| `--header-height: 56px` | Sticky app header height |
| `max-width: 1400px` | Page content container (centered) |
| `max-width: 100%` | Content below 1440px |

---

### 8. Component Patterns

#### 8.1 App Shell

```
┌───────────────────── App Header (56px, sticky, dark-teal) ────────────┐
│  [Brand Accent] Lakelink Fiber — Provable Resilience   [Nav Tabs]  [●]│
├───────────────────────────────────────────────────────────────────────┤
│  <main id="main-content" class="page-content">                       │
│    ┌─ Section ──────────────────────────────────────────────────┐    │
│    │  <h2>Section Title</h2>                                    │    │
│    │  <Component />                                             │    │
│    └────────────────────────────────────────────────────────────┘    │
│  </main>                                                             │
└───────────────────────────────────────────────────────────────────────┘
```

* Skip-nav link: first element, visually hidden until focused (WCAG 2.4.1)
* Header: `role="banner"`, sticky top, `z-index: 100`
* Main: `id="main-content"`, `role="main"`
* Nav: `role="navigation"`, `aria-label="Main navigation"`
* Page titles: set per-route via `document.title` (WCAG 2.4.2)
* `document.documentElement.lang = "en"` set in root layout

#### 8.2 KPI Cards

```css
.kpi-card {
  background: white;
  border-radius: 8px;
  padding: 16px;
  min-height: 96px (80px mobile);
  box-shadow: card;
  border-left: 4px solid [severity color];
}
```

* Grid: `repeat(auto-fit, minmax(200px, 1fr))` → 2-col tablet, 1-col mobile
* Structure: `.kpi-label` (12px uppercase) → `.kpi-value` (22px teal) → optional `.kpi-sub`
* Severity variants: `.critical`, `.high`, `.warning`, `.success` set left border color
* Accessibility: each card has `role="group"` + `aria-label` describing metric + value
* Loading: `aria-busy="true"` with skeleton placeholders matching card count

#### 8.3 Data Tables

```css
.data-table { background: white; border-radius: 8px; box-shadow: card; overflow: hidden; }
.data-table th { background: dark-teal; color: white; 12px uppercase; }
.data-table tbody tr:nth-child(even) { background: platinum; }
.data-table tbody tr:hover { background: teal @ 5%; }
```

* Sortable headers: `th[aria-sort]` with cursor pointer, focus-visible ring
* Horizontal scroll on tablet: `overflow-x: auto; min-width: 700px`
* Pagination: `.pagination-bar` at bottom with page controls + page-size select
* Empty state: centered icon + message + hint text
* Expandable rows: `.hazard-detail-row` with teal 3% background

#### 8.4 Badges

```css
.badge {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 9999px;
  font-size: 12px;
  font-weight: 600;
  text-transform: uppercase;
}
```

**Tinted-bg + dark-text pattern** (WCAG AA compliant):  
* `.critical` → `#FEE2E2` bg, `#991B1B` text  
* `.high` → `#FFEDD5` bg, `#9A3412` text  
* `.medium` → `#FEF3C7` bg, `#92400E` text  
* `.low` → `#DCFCE7` bg, `#2E7D32` text  

Status variants: `.pending`, `.in_progress`, `.completed`, `.cancelled`  
Hazard variants: `.severe_weather`, `.earthquake`, `.flood`, `.wildfire`, `.dig_ticket`

#### 8.5 Rating Pills

```css
.rating-pill {
  width: 28px (44px mobile);
  height: 28px (44px mobile);
  border-radius: 50%;
  font-size: 13px;
  font-weight: 700;
  text-align: center;
}
```

Grades A–F use tinted-bg + dark-text pattern (see §2.5). Mobile enlarges to 44px for touch targets.

#### 8.6 Buttons

| Variant | Class | Background | Text | Border |
| --- | --- | --- | --- | --- |
| Primary | `.btn-primary` | `--lf-dark-teal` | white | none |
| Outline | `.btn-outline` | transparent | `--lf-dark-teal` | 1px teal |
| Danger | `.btn-danger` | `--lf-risk-red` | white | none |

* Base: `min-height: 36px` (44px on mobile), `border-radius: 4px`
* Disabled: `opacity: 0.5`, `cursor: not-allowed`, `pointer-events: none`
* Focus: `2px solid dark-teal, 2px offset`

#### 8.7 Score Gauge (inline)

```css
.score-gauge { display: inline-flex; align-items: center; gap: 8px; }
.gauge-bar { width: 60px (40px mobile); height: 8px; border-radius: 4px; background: platinum; }
.gauge-fill { height: 100%; border-radius: 4px; transition: width 0.3s; }
```

Fill color classes: `.excellent`, `.good`, `.fair`, `.poor`, `.failing`

#### 8.8 Toast Notifications

* Fixed bottom-right, `z-index: 1000`
* Base: dark-teal bg, white text, dropdown shadow
* Variants: `.success` (green), `.error` (red)
* Slide-in animation: `translateX(100%) → translateX(0)`

#### 8.9 Filter Bar

```css
.filter-bar { display: flex; align-items: center; gap: 16px; margin-bottom: 16px; }
.filter-select { padding: 6px 12px; border-radius: 6px; border: 1px solid platinum; }
```

#### 8.10 Data Source Badge

* Pill shape (16px radius), 11px uppercase
* `.mock`: amber tinted bg + amber text + amber dot
* `.live`: green tinted bg + green text + green dot
* `role="status"` for screen readers

---

### 9. Topology Components

#### 9.1 Toolbar

* Sticky below header (`top: --header-height`), `z-index: 50`
* White background, card shadow, bottom radius
* Button groups with 1px platinum dividers
* All buttons 44×44px min (touch target)

#### 9.2 Canvas

* `.topo-canvas-wrap`: platinum bg, 8px radius, min-height 500px (300px mobile)
* SVG fills 100% width/height

#### 9.3 Nodes

* Region nodes: hover → orange stroke (3px), focus → dark-teal stroke (3px)
* Site nodes: same hover pattern
* SRLG highlight: `drop-shadow` pulse animation (2s ease-in-out, infinite)

#### 9.4 Legend Panel

* Absolute bottom-left in canvas, card shadow
* Min 200px, max 280px
* Responsive: relative layout on tablet+
* Collapsible with collapse button

#### 9.5 Detail Side Panel

* Absolute right, 400px width (100% on tablet, full-height on mobile)
* Slide-in animation (translateX)
* Sticky header with close button (44×44px)
* `role="dialog"`, auto-focus, Escape-to-close

#### 9.6 Breadcrumb

* Flex row with separator chevrons
* Button links: teal text, hover teal 6% bg

---

### 10. Accessibility Checklist

#### 10.1 Color & Contrast

* WCAG 2.1 AA minimum: 4.5:1 for normal text, 3:1 for large text
* Orange (#F26522) → large text/icons only on white (3.07:1)
* Always pair color with secondary cue (icon, pattern, text label)
* All badge text uses dark-on-tinted pattern for ≥4.5:1 ratio

#### 10.2 Focus Management

* Global visible focus ring: `2px solid dark-teal, 2px offset`
* Header nav links: `2px solid white, 2px offset` (on dark bg)
* Escape key closes hamburger nav and detail panels
* Skip-nav link is first focusable element

#### 10.3 Touch Targets

* Minimum: 44×44px on mobile for all interactive elements
* Desktop minimum: 24×24px (WCAG 2.5.8)
* Buttons: 36px min-height desktop → 44px mobile
* Rating pills: 28px desktop → 44px mobile
* Pagination buttons: 44×44px mobile

#### 10.4 ARIA Patterns

| Pattern | ARIA | Where Used |
| --- | --- | --- |
| KPI card | `role="group"` + `aria-label="{Metric}: {Value}"` | scorecard-header |
| Navigation | `role="navigation"` + `aria-label="Main navigation"` | __root |
| Current page | `aria-current="page"` | active nav link |
| Hamburger | `aria-expanded`, `aria-controls`, `aria-label` | nav toggle |
| Sort header | `aria-sort="ascending\|descending\|none"` | table headers |
| Toggle switch | `role="switch"` + `aria-checked` | topology overlays |
| Loading skeleton | `aria-busy="true"` + `aria-label` | Suspense fallbacks |
| Detail panel | `role="dialog"` + auto-focus + Escape | topology panel |
| Data source | `role="status"` | header badge |
| Decorative icons | `aria-hidden="true"` | SVG decorations |
| Informational SVG | `role="img"` + `aria-label` | topology graph |

#### 10.5 Motion

* `@media (prefers-reduced-motion: reduce)` — all animations/transitions set to 0.01ms
* Explicit disable for the `srlg-pulse` / `srlg-pulse-critical` SRLG highlight animations
* Skeleton pulse, toast slide-in, panel slide-in all respect reduced-motion

#### 10.6 Semantic HTML

* `<html lang="en">` set in root layout
* `<header role="banner">`, `<main role="main">`, `<nav>`
* `<section aria-label="...">` for each content section
* Descriptive `<title>` per route (WCAG 2.4.2)

---

### 11. Responsive Breakpoints

| Breakpoint | Width | Layout Changes |
| --- | --- | --- |
| XL (Desktop) | ≥ 1440px | `max-width: 1400px` centered container |
| Desktop | 1024–1439px | `max-width: 100%` full-width container |
| Tablet | 768–1023px | Hamburger nav, 2-col KPI grid, table horizontal scroll, full-width detail panel (50vh from bottom), relative legend |
| Mobile | < 768px | 1-col KPI grid, compact header (15px), full-height detail panel, 44px touch targets, compact toolbar, reduced canvas min-height (300px) |

---

### 12. Iconography

| Property | Value |
| --- | --- |
| Library | Lucide React |
| Stroke | 1.5px |
| Inline size | 16px |
| Button size | 20px |
| Standalone size | 24px |
| Color | Inherit from parent text |

Hazard icon sizing by severity:
* Critical: 24×24px (no motion; the hazard pulse was retired in BUG-DW-156/157)
* Major: 20×20px
* Moderate/Minor: 16×16px

---

### 13. Animation Catalog

| Name | Duration | Easing | Usage |
| --- | --- | --- | --- |
| `srlg-pulse-critical` | 1.5s | ease-in-out, infinite | Critical SRLG highlight red glow (only while Show SRLGs is on) |
| `srlg-pulse` | 2s | ease-in-out, infinite | SRLG highlight drop-shadow |
| `toast-slide-in` | 0.3s | ease | Toast notification entry |
| `panel-slide-in` | 0.2s | ease | Detail panel entry |
| `skeleton-pulse` | 1.5s | ease-in-out, infinite | Loading skeleton placeholders |

All animations are disabled under `prefers-reduced-motion: reduce`.

---

### 14. Naming Conventions

| Asset Type | Convention | Example |
| --- | --- | --- |
| CSS variables | `--lf-{semantic-name}` | `--lf-dark-teal`, `--lf-accent-orange` |
| CSS classes | lowercase kebab-case | `.kpi-card`, `.data-table`, `.topo-toolbar` |
| React components | PascalCase | `ScorecardHeader`, `ServiceTable`, `HazardCrosswalkTable` |
| Route files | lowercase kebab-case | `index.tsx`, `actions.tsx`, `hazards.tsx`, `topology.tsx` |
| API endpoints | `/api/{resource}` | `/api/scores`, `/api/actions`, `/api/health` |
| Utility classes | short kebab-case | `.ml-auto`, `.mt-lg`, `.mb-md`, `.text-sm`, `.text-caption` |

---

### 15. Forbidden Terms

| Forbidden | Replacement |
| --- | --- |
| Lumen | Lakelink Fiber |
| Lumen Technologies | Lakelink Fiber |
| `lumen` (in variable names) | `lf` or `lakelink` |
| `--lf-lumen-*` | `--lf-accent-*` or `--lf-{semantic}` |

---

### 16. File Inventory

| File | Lines | Purpose |
| --- | --- | --- |
| `lakelink-theme.css` | 1244 | Single CSS source of truth — all tokens, components, responsive rules |
| `__root.tsx` | 130 | App shell: header, nav, skip-nav, route titles, lang |
| `index.tsx` | 59 | Dashboard route: scorecard KPIs + hazard summary + service table + product catalog |
| `actions.tsx` | 33 | Action queue route |
| `hazards.tsx` | 45 | Hazard exposure crosswalk route |
| `topology.tsx` | ~800 | Network topology visualization route |
| `scorecard-header.tsx` | 111 | KPI header with Suspense + ErrorBoundary pattern |
| `service-table.tsx` | — | Per-service resilience table with score gauges |
| `action-queue-table.tsx` | — | Action queue with Lakebase state management |
| `hazard-crosswalk-*.tsx` | — | Hazard KPIs, summary table, crosswalk matrix |

---

### 17. Bug Tracker

#### Resolved (verified 2026-10-23)

Filed session 16, fixed by @app-developer in P14-UX-TOPO-POLISH, verified by @designer session 17:

| Bug | Severity | Fix | Verification |
| --- | --- | --- | --- |
| BUG-DW-042 | Medium | `.detail-label` → `#5c5c5c` (5.12:1) | CSS line 1184 ✅ |
| BUG-DW-043 | Medium | `.legend-section-title` → `#5c5c5c` (5.12:1) | CSS line 1038 ✅ |
| BUG-DW-044 | Medium | `.topo-legend-collapse-btn` padding 6px 4px, min-height 24px | CSS line 1069-1070 ✅ |
| BUG-DW-045 | Low | Extracted to `.panel-section-title`, `.panel-conduit-item` classes | CSS lines 1244-1264 ✅ |
| BUG-DW-046 | Low | Extracted to `.topo-loading` class | CSS lines 1266-1274 ✅ |

#### Open

None. All known bugs are resolved.

---

*This document is the canonical reference for all Lakelink Fiber UX work. When in doubt, match the patterns here. @designer findings based on this system are binding.*

---

## Part 3: UX-DESIGN-SPEC

<!-- Former file: apps/UX-DESIGN-SPEC.md (verbatim; headings demoted one level) -->

## Lakelink Fiber — Provable Resilience Intelligence App
### Binding UX Design Specification

**Author:** @designer · **Date:** 2026-10-19 · **Status:** BINDING  
**Task:** P3-APP-UX-REVIEW · **Priority:** HIGH  
**Applies to:** Resilience Scorecard app, Action Queue app, all UI surfaces in this project

> All findings in this document are **binding** per project charter.
> @app-developer MUST implement these requirements before any UX review can pass.

---

### 1. Brand Design Tokens

**BRANDING MANDATE:** Use "Lakelink Fiber" everywhere. Never "Lumen" or "Lumen Technologies".

#### 1.1 Color Palette

| Token Name | Hex | Usage | Contrast Ratio (on white) |
| --- | --- | --- | --- |
| `--lf-dark-teal` | `#006272` | Primary actions, headers, nav background, link text | 7.14:1 ✅ AAA |
| `--lf-platinum` | `#E8E8E8` | Backgrounds, card surfaces, dividers | N/A (background) |
| `--lf-iron` | `#4D4D4D` | Body text, secondary labels | 7.75:1 ✅ AAA |
| `--lf-accent-orange` | `#F26522` | Accent: alerts, critical badges, CTAs | 3.07:1 ⚠️ Large text only |
| `--lf-white` | `#FFFFFF` | Text on dark-teal, card backgrounds | — |
| `--lf-risk-red` | `#D32F2F` | Critical resilience score (<40) | 5.73:1 ✅ AA |
| `--lf-risk-amber` | `#F9A825` | Moderate resilience score (40–69) | Use on dark bg only |
| `--lf-risk-green` | `#2E7D32` | Healthy resilience score (≥70) | 5.92:1 ✅ AA |

#### 1.2 Contrast Rules (WCAG 2.1 AA)

* **Normal text (< 18pt):** minimum 4.5:1 contrast ratio
* **Large text (≥ 18pt bold or ≥ 24pt):** minimum 3:1 contrast ratio
* **Accent orange `#F26522` MUST NOT be used for normal-size text on white.** Use only for:
  * Large bold headings (≥ 18pt bold)
  * Icon badges with adjacent text labels
  * Filled buttons with white text (orange bg + white text = 3.07:1, acceptable for large UI controls only with `aria-label`)
* **All interactive elements** must have a visible focus indicator (3:1 contrast vs surrounding)

#### 1.3 Typography

| Role | Font | Weight | Size | Line Height | Color |
| --- | --- | --- | --- | --- | --- |
| H1 (page title) | Inter | 700 | 28px | 1.3 | `--lf-dark-teal` |
| H2 (section) | Inter | 600 | 22px | 1.35 | `--lf-dark-teal` |
| H3 (card title) | Inter | 600 | 18px | 1.4 | `--lf-iron` |
| Body | Inter | 400 | 14px | 1.5 | `--lf-iron` |
| Caption / Label | Inter | 500 | 12px | 1.4 | `--lf-iron` at 80% opacity |
| Monospace (IDs, codes) | JetBrains Mono | 400 | 13px | 1.4 | `--lf-iron` |

#### 1.4 Spacing Scale

`4px` base unit: `xs=4px`, `sm=8px`, `md=16px`, `lg=24px`, `xl=32px`, `xxl=48px`

---

### 2. Layout & Responsive Breakpoints

#### 2.1 Grid System

| Breakpoint | Name | Columns | Gutter | Sidebar |
| --- | --- | --- | --- | --- |
| ≥1440px | Desktop XL | 12 | 24px | 280px collapsed to 64px |
| 1024–1439px | Desktop | 12 | 20px | 240px collapsed to 56px |
| 768–1023px | Tablet | 8 | 16px | Hidden (hamburger) |
| < 768px | Mobile | 4 | 12px | Hidden (hamburger) |

#### 2.2 Page Structure

```
┌─────────────────────────────────────────────────────┐
│  Top Bar: Lakelink Fiber logo │ App title │ User    │
├──────┬──────────────────────────────────────────────┤
│ Side │  Breadcrumb: Portfolio > Service > Detail     │
│ Nav  ├──────────────────────────────────────────────┤
│      │  KPI Strip: 4 metric cards (responsive wrap) │
│      ├──────────────────────────────────────────────┤
│      │  Primary Content: Scorecard / Map / Table    │
│      ├──────────────────────────────────────────────┤
│      │  Secondary: Action Queue / Timeline          │
└──────┴──────────────────────────────────────────────┘
```

* Top bar: 56px height, `--lf-dark-teal` background, white text
* Side nav: dark-teal gradient, white nav items, active = `--lf-accent-orange` left border
* Content area: `--lf-platinum` background, white cards with 8px border-radius, `box-shadow: 0 1px 3px rgba(0,0,0,0.08)`

---

### 3. Component Specifications

#### 3.1 Resilience Score Badge

* Circular gauge (120px diameter on desktop, 80px on mobile)
* Score 0–100 displayed center, 28px bold
* Ring color: `--lf-risk-red` (< 40), `--lf-risk-amber` (40–69), `--lf-risk-green` (≥ 70)
* `role="meter"`, `aria-valuenow`, `aria-valuemin="0"`, `aria-valuemax="100"`, `aria-label="Resilience score: {n} out of 100"`

#### 3.2 KPI Metric Card

* 4-card strip, equal width, responsive wrap to 2x2 below 1024px, stack on mobile
* Structure: label (caption) → value (H2 size, `--lf-dark-teal`) → trend arrow + delta
* Min-height: 96px; padding: `md` all sides
* `role="group"`, `aria-label="{metric name}: {value}"`

#### 3.3 Data Table

* Sticky header row with `--lf-dark-teal` background, white text
* Alternating row stripes: white / `--lf-platinum`
* Sortable columns: visible sort indicator (▲/▼), `aria-sort` attribute
* Row hover: light teal tint (`#006272` at 5% opacity)
* Pagination: 25 rows default, selector for 10/25/50/100
* **Keyboard:** all interactive cells reachable via Tab, sort via Enter/Space

#### 3.4 Action Queue Item

* Card list, each card: severity badge (left) + title + service ID + timestamp + assignee
* Severity badge: uses risk colors, min 44×44px touch target
* Swipe-to-dismiss on mobile (with undo toast, 5s timeout)
* `role="listitem"`, full card is keyboard-focusable

#### 3.5 Map View (Geospatial)

* Use Mapbox GL JS or Deck.gl
* Default center: continental US, zoom 4
* Path overlays: conduit/span polylines colored by resilience score
* Hazard overlays: semi-transparent polygons (wildfire=red, flood=blue, weather=amber)
* **A11y:** All map data must have a parallel table view toggle. Maps are `role="img"` with `aria-label` summary.

---

### 4. Accessibility Requirements (WCAG 2.1 AA)

#### 4.1 Mandatory Checklist

- [ ] All images/icons have `alt` text or `aria-label`
- [ ] Color is never the sole means of conveying information (add icons/text alongside)
- [ ] Focus order follows visual reading order (left-to-right, top-to-bottom)
- [ ] All interactive elements have visible focus ring (2px solid `--lf-dark-teal`, 2px offset)
- [ ] Touch targets ≥ 44×44px on mobile
- [ ] Form inputs have associated `<label>` elements
- [ ] Error messages are announced via `aria-live="polite"`
- [ ] Modals trap focus and return focus on close
- [ ] Data visualizations provide text alternatives
- [ ] Page has proper heading hierarchy (single H1, sequential H2/H3)
- [ ] `lang="en"` on `<html>` element
- [ ] No content flashes more than 3 times per second
- [ ] Reduced-motion media query respected for animations

#### 4.2 Screen Reader Landmarks

```html
<header role="banner">        <!-- Top bar -->
<nav role="navigation">        <!-- Side nav -->
<main role="main">             <!-- Content area -->
  <section aria-label="KPIs">  <!-- Metric strip -->
  <section aria-label="...">   <!-- Each content region -->
</main>
```

---

### 5. Interaction Patterns

#### 5.1 Loading States

* Skeleton screens (not spinners) for initial page load
* Pulse animation on `--lf-platinum` → white gradient
* Inline loading indicators for table data refresh
* `aria-busy="true"` on loading containers

#### 5.2 Error States

* Inline error banners: `--lf-risk-red` left border, light red background
* Retry button with exponential backoff (1s, 2s, 4s)
* Empty state: illustration + "No data available" + suggested action

#### 5.3 Notifications

* Toast notifications: bottom-right, auto-dismiss 5s, manual dismiss always available
* Critical alerts: sticky banner at top, requires explicit dismiss
* All toasts have `role="alert"` or `role="status"`

---

### 6. Performance Targets

| Metric | Target |
| --- | --- |
| First Contentful Paint | < 1.5s |
| Largest Contentful Paint | < 2.5s |
| Cumulative Layout Shift | < 0.1 |
| First Input Delay | < 100ms |
| Bundle size (gzipped) | < 250KB JS, < 50KB CSS |

---

### 7. Review Findings

#### FINDING-01: No App Scaffold Exists (2026-10-19)

**Severity:** CRITICAL — **RESOLVED (2026-10-20)**  
**Status:** P3-APP-SCAFFOLD completed by @app-developer. 14-file scaffold delivered with FastAPI backend + React/TypeScript frontend.  
**Tasks filed:** P3-APP-SCAFFOLD-BRAND, P3-APP-SCAFFOLD-A11Y, P3-APP-SCAFFOLD-RESPONSIVE

#### FINDING-02: Missing ARIA Landmarks & Roles (2026-10-20)

**Severity:** HIGH  
**Status:** OPEN — filed as UX-REM-A11Y-LANDMARKS  
**Details:**
* Route pages (`index.tsx`, `actions.tsx`) lack `role="banner"` on `<header>`, `role="navigation"` on `<nav>`, `role="main"` on `<main>`
* `ScoreGauge` component has no `role="meter"`, `aria-valuenow`, `aria-valuemin`, `aria-valuemax`, `aria-label`
* KPI cards lack `role="group"` and `aria-label="{metric}: {value}"`
* Sortable `<th>` in `service-table.tsx` missing `aria-sort`, `role="columnheader"`, keyboard Enter/Space handler
* Filter buttons in `action-queue-table.tsx` missing `aria-pressed` toggle state
* No skip-navigation link for keyboard users
* `<html lang="en">` not declared

#### FINDING-03: No Visible Focus Indicators (2026-10-20)

**Severity:** HIGH  
**Status:** OPEN — filed as UX-REM-A11Y-FOCUS  
**Details:** Theme CSS has zero `:focus-visible` styles. Spec mandates `outline: 2px solid var(--lf-dark-teal); outline-offset: 2px` on all interactive elements.

#### FINDING-04: Touch Targets Below 44×44px Minimum (2026-10-20)

**Severity:** MEDIUM  
**Status:** OPEN — filed as UX-REM-A11Y-TOUCH  
**Details:** `.btn` padding `6px 14px` yields ~30px height. `.rating-pill` is 28×28px. Both fail WCAG 2.1 AA 44×44px mobile touch target.

#### FINDING-05: Zero Responsive Breakpoints (2026-10-20)

**Severity:** HIGH  
**Status:** OPEN — filed as UX-REM-RESPONSIVE  
**Details:**
* `lakelink-theme.css` has zero `@media` queries despite spec defining 4 breakpoints
* Nav tabs overflow on narrow screens — no hamburger menu for tablet/mobile
* 9-column service table has no horizontal scroll wrapper — overflows on mobile
* No `@media (prefers-reduced-motion: reduce)` for gauge transitions

#### FINDING-06: Duplicated Header/Nav Across Routes (2026-10-20)

**Severity:** MEDIUM  
**Status:** OPEN — filed as UX-REM-LAYOUT-ROOT  
**Details:** Both `index.tsx` and `actions.tsx` render identical `<header>` + `<nav>`. Must extract to a shared root layout component (`_root.tsx` or `_layout.tsx`) to enforce consistency and DRY.

#### FINDING-07: Missing Pagination & Empty States (2026-10-20)

**Severity:** MEDIUM  
**Status:** OPEN — filed as UX-REM-TABLE-UX  
**Details:**
* Service table has no pagination (spec: 25 rows default, 10/25/50/100 selector)
* No empty-state design when filters return zero rows
* No toast/notification when action status is updated

#### FINDING-08: Emoji Icons Instead of Lucide (2026-10-20)

**Severity:** LOW  
**Status:** OPEN — filed as UX-REM-ICONS  
**Details:** `ACTION_TYPE_ICONS` in `action-queue-table.tsx` uses emoji (🔀🛠️📨). Emojis render inconsistently across OS/browser. Replace with Lucide React icons per brand guide.

#### FINDING-09: Inline Styles Instead of CSS Classes (2026-10-20)

**Severity:** LOW  
**Status:** OPEN — filed as UX-REM-CSS-HYGIENE  
**Details:** Several components use inline `style={{}}` props. Convert to theme CSS utility classes for maintainability and consistency.

---

### Appendix A: CSS Custom Properties Template

```css
:root {
  /* Lakelink Fiber Brand */
  --lf-dark-teal: #006272;
  --lf-platinum: #E8E8E8;
  --lf-iron: #4D4D4D;
  --lf-accent-orange: #F26522;
  --lf-white: #FFFFFF;

  /* Risk Severity */
  --lf-risk-red: #D32F2F;
  --lf-risk-amber: #F9A825;
  --lf-risk-green: #2E7D32;

  /* Spacing */
  --space-xs: 4px;
  --space-sm: 8px;
  --space-md: 16px;
  --space-lg: 24px;
  --space-xl: 32px;
  --space-xxl: 48px;

  /* Typography */
  --font-primary: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  --font-mono: 'JetBrains Mono', 'Fira Code', monospace;

  /* Elevation */
  --shadow-card: 0 1px 3px rgba(0, 0, 0, 0.08);
  --shadow-dropdown: 0 4px 12px rgba(0, 0, 0, 0.12);
  --shadow-modal: 0 8px 24px rgba(0, 0, 0, 0.16);

  /* Border */
  --radius-sm: 4px;
  --radius-md: 8px;
  --radius-lg: 16px;
  --radius-full: 9999px;
}
```

---

*This specification is a living document. @designer reviews are authoritative — deviations require written @designer approval.*

---

## Part 4: V4-KPI-COPY-SPEC

<!-- Former file: apps/V4-KPI-COPY-SPEC.md (verbatim; headings demoted one level) -->

## V4 KPI Copy and UI Spec (BINDING)

Owner: @designer. Task: P35-DESIGN-V4-KPI-COPY-SPEC (2026-10-25). App: `apps/resilience-scorecard`.
Sources: DEC-PRI-REV-PROTECTED-DEFINITION, DEC-PRI-BB-SRLG-DISCLOSURE, DEC-PRI-FREEZE-V4-SCOPE (incl. B12 amendment), P29-DA-REV-PROTECTED-DEDUP, P34-DA-BB-SRLG-BLIND-IMPACT, P35-DE-V4-CONDUIT-COVERAGE-CLASS.

### 0. Gating (applies to every item below)

* The demo stays on PRI-DEMO-FREEZE-v3. **No item in this spec ships to the demo UI before the @pm v4 cutover** (target no earlier than 2026-10-28).
* Build all changes behind one config flag, `PRI_V4_KPIS` (app.yaml env var, default `false`). With the flag off, the UI must render exactly as it does today.
* Pre-cutover, the backbone disclosure is a speaker note only (DEC-PRI-BB-SRLG-DISCLOSURE). Do not add BB copy to the v3 UI.
* Company name in all copy is **Lakelink Fiber**. Never use the customer's real name.

### 1. MRC Protected (replaces every "Revenue Protected" / "Revenue at risk avoided")

**Definition (verbatim, use in the tooltip and README):** Monthly recurring charge of distinct services with at least one completed proactive action. Each service is counted once.

**Source:** `mv_mrc_protected_v4_candidate` (renamed by @data-analyst at cutover, P30-DA-GENIE-MRC-PROTECTED-CUTOVER). Reference value: $72,767,771 over 4,625 services (57.8% of $125.81M total MRC).

| Element | Spec |
| --- | --- |
| Placement | Action Queue page, `ActionSummaryCards` row, 5th card, directly after **Completed**. It is an outcome of completed actions, so it belongs next to them. Do not add it to the scorecard header. |
| Card class | `kpi-card success` (green left border #2E7D32; the border is decoration, not information). |
| Label | `MRC Protected` (CSS uppercases it). |
| Value | `$72.8M` + `<span class="kpi-sub">/mo</span>`. Format: `$` + millions to 1 dp + `M`. Under $1M use `$###K`. |
| Sub-line | `4,625 services · 57.8% of MRC` (12px, solid iron #4D4D4D). Thousands separators required. |
| Info control | Lucide `Info` 16px, 1.5px stroke, inside a 24x24px button, `aria-label="About MRC Protected"`, `aria-describedby` pointing at the tooltip. |
| aria-label (card) | `MRC Protected: $72.8 million per month across 4,625 services with at least one completed action` |
| Null / error | If the measure is null or the query fails, do **not** render the card. Never show `$0`. |

**Banned strings (anywhere in UI, aria, tooltips, Genie suggestions, README):** `Revenue Protected`, `Revenue at risk avoided`, `Revenue saved`, `Revenue Protected USD`. Never compute the value by summing per action (that is the $76.45M fan-out bug).

**Unit consistency (same flag):** the scorecard header **Revenue at Risk** card is also monthly. Append `<span class="kpi-sub">/mo</span>` to its value and add `per month` to its aria-label. Both money KPIs must show the same unit.

### 2. Backbone SRLG coverage disclosure

Fact base: shared-risk (SRLG) derivation covers the metro/access span layer (`SPAN-*`). Backbone (`BB-*`, 92 spans / 31 routes) has no SRLG rows until BUG-DP-069 ships. 7,531/8,000 services cross BB hops, and 1,222/2,395 sold-diverse services put working and protect on the same BB route.

The UI state depends on one backend field, `bb_srlg_coverage: "complete" | "partial"` (in the scorecard summary). It is `partial` until @qa passes the BUG-DP-069 gate (QA-B gates).

#### 2.1 When `bb_srlg_coverage = partial`

| Surface | Required copy / behavior |
| --- | --- |
| Scorecard header, **SRLG Groups** card | Sub-line: `Metro/access spans only`. Add an Info button (spec as in §1) with tooltip: `Backbone (BB-*) routes are modeled at long-haul grain. Their shared-risk groups ship in a later build, so diversity on backbone hops is not yet verified.` aria-label: `SRLG Groups: {n}, metro and access spans only` |
| Topology legend, **Shared Risk Groups** section | Last line, 12px solid iron #4D4D4D: `Coverage: metro/access spans. Backbone not yet included.` |
| Topology, BB-* edges | No SRLG badge. Edge aria-label and hover text end with `Backbone span: shared-risk data not available`. **Never** say `No shared risk` or `0 SRLGs` for a BB span. |
| Diversity badge (service panel) | If the service crosses BB hops (`crosses_backbone = true` in `ServiceDiversityOut`) and its status is `fully_diverse` or `partially_diverse`, append a second line in the badge: `Backbone unverified`. Include it in the badge aria-label. Leave the color unchanged; this is text, not a new color. |
| Diversity percentages | Any diversity % in UI copy must be labelled `(metro/access)`. Do not present a network-wide diversity %. |

#### 2.2 When `bb_srlg_coverage = complete`

* SRLG Groups sub-line: `Metro, access and backbone`. Remove the tooltip caveat (keep the Info button with the definition: `Groups of spans that share a physical risk, such as a conduit, bridge or central office.`).
* Remove the legend coverage line, the BB edge caveat and the `Backbone unverified` line. BB edges get SRLG badges like any other edge.

### 3. Conduit coverage class (B12, same flag)

Source: `physical_resource_conduit_v4_candidate.span_coverage_class` (REAL_SEGMENTED 55 / BB_ONLY 90 / INVENTORY_ONLY 1,824).

* Topology adds a filter chip group labelled `Conduits`. Options: `Segmented (55)`, `Backbone only (90)`, `Inventory only (1,824)`. The default selection is Segmented + Backbone only (conduits with span geometry), per the DEC-PRI-FREEZE-V4-SCOPE amendment. Counts come from the API, not hard-coded.
* Chips use `role="checkbox"` + `aria-checked`, the same pattern as the overlay toggles. Selected = dark teal #006272 fill with white text (7.02:1). Unselected = white with a teal border and teal text.
* Inventory-only conduits, when shown, render with a dotted iron stroke (`2,4`) and the hover/aria text `Inventory only: no span geometry`. Add the matching legend item.

### 4. Accessibility requirements (WCAG 2.1 AA)

| Pair | Ratio | Result |
| --- | --- | --- |
| Iron #4D4D4D sub-line / disclosure text on white | 8.45:1 | PASS (use solid iron, not the 80% alpha label color, for disclosure text) |
| Dark teal #006272 value on white | 7.02:1 | PASS |
| White on dark teal chip | 7.02:1 | PASS |
| Existing `.kpi-label` rgba(77,77,77,0.8) on white (approx. #717171) | about 4.8:1 | PASS, but do not reuse it for caveat text |

* Tooltips (SC 1.4.13): open on hover **and** keyboard focus, dismiss on Esc, stay open while hovered, and never cover the KPI value.
* The Info button must be reachable by Tab. Focus ring is 2px solid dark teal #006272 with offset 2px, the existing `.btn:focus-visible` token on white surfaces (7.02:1).
* Caveats are text. Never rely on an asterisk, color, or icon alone (SC 1.4.1).
* Reflow (SC 1.4.10): at 320px the 5-card action row wraps (the existing `auto-fit minmax(200px,1fr)` grid is fine). The sub-line must wrap, not truncate.

### 5. Acceptance checks (@designer verifies)

1. With `PRI_V4_KPIS=false`, the UI is pixel-identical to the v3 freeze.
2. `grep -riE "revenue (protected|at risk avoided|saved)"` over `ui/` and `backend/` returns 0 hits.
3. The MRC Protected card shows $72.8M/mo, 4,625 services, 57.8%; the aria-label matches §1.
4. With `bb_srlg_coverage=partial`, all four §2.1 surfaces show the caveat. Switching to `complete` removes it.
5. Topology defaults to 145 conduits (55+90). Chip counts come from the API.
6. The tooltip passes keyboard + Esc + hover tests. Contrast is as in §4.

### 6. v3 to v4 delta: presenter copy and INTERIM badge (P40-DESIGN-V4-DELTA-PRESENTER-COPY, 2026-10-26)

Source: `kpi_delta_attribution_v4_candidate` (report_status = INTERIM, interim-1). Decision record: DEC-PRI-V4-DELTA-PRESENTER-COPY. The same gating as §0 applies. Before cutover this section is a speaker note only.

#### 6.1 Narrative frame (binding wording)

* Headline: **Same network, more honest measurement.**
* Rule: the score went down because measurement got better, not because the network got worse. Never say `worse`, `declined`, `dropped`, `deteriorated` or `regression` about the v4 score. Use `recalibrated`, `now accounts for`, `newly visible`.
* Three beats:
  1. **What changed.** Hazard proximity is now measured along each span's full route instead of only at its midpoint. Lakelink Fiber now sees about 1.23M hazard-to-service links, up from about 613K.
  2. **What moved.** Average resilience score went from 61.6 to 56.8. 239 more services are now critical (1,087 total), and MRC at risk went from $48.4M/mo to $54.4M/mo. No service left the critical tier. The change only adds visibility.
  3. **Why it matters.** These exposures were real in v3 and simply not visible. Finding them before a cut is the product's job.
* Diversity: `74.2% (metro/access), unchanged in this interim build. Backbone shared-risk scoring has not landed yet.`
* MRC Protected ($72.8M/mo, 4,625 services) is a **new definition** (each service counted once). Do not present it as a delta against any earlier Revenue Protected figure. That figure is banned (§1) and could not be compared anyway because it was a fan-out.

#### 6.2 INTERIM badge (UI, behind PRI_V4_KPIS, shown only while report_status = INTERIM)

| Element | Spec |
| --- | --- |
| Where | The Avg Score, Critical and Revenue at Risk cards on the scorecard header, plus any v3-to-v4 delta view. Not on MRC Protected, which has no v3 counterpart. |
| Visible text | `Interim` (12px, 600 weight, CSS uppercase) |
| Style | Platinum #E8E8E8 fill, iron #4D4D4D text (6.9:1 PASS), 1px iron border, 4px radius, plus a 3px accent-orange #F26522 (`--lf-accent-orange`) left accent that is decorative only. **Never** use orange text on white (3.15:1 FAIL) or iron on orange (2.68:1 FAIL). |
| Tooltip (Info pattern from §1) | `Preliminary v4 figures. Only the hazard-distance fix is included so far. Backbone segmentation and shared-risk updates are still being scored, so these numbers will change.` |
| aria-label | `Interim figure, v4 candidate, subject to change` |
| Removal | Driven by the API (`report_status`). When it is FINAL the badge is gone, with no code change. Never hard-code it. |

#### 6.3 `(metro/access)` qualifier

* Attach it to every diversity % and SRLG count while `bb_srlg_coverage = partial`. Place it on the same line right after the number, joined with a non-breaking space: `74.2%\u00A0(metro/access)`.
* aria and speech: say `metro and access`, never the slash form.
* When the field is `complete`, remove it (see §2.2).

#### 6.4 Number formatting

| KPI | Display | Delta |
| --- | --- | --- |
| Avg score | 1 dp: `61.6 → 56.8` | `−4.8` (U+2212 minus sign) |
| Critical services | thousands separator: `848 → 1,087` | `+239` |
| MRC at risk | `$48.4M/mo → $54.4M/mo` | `+$6.0M/mo` |
| Diversity | `74.2% (metro/access)` | `no change` (words, not `0.0`) |

* Round half up from the raw values, and check that display arithmetic reconciles (61.6 − 56.8 = 4.8, 54.4 − 48.4 = 6.0). Never show 2 dp (61.55) in the UI.
* Arrows: use `→` with an aria-label of `to`, for example `Average score 61.6 to 56.8, interim`.
* Delta color: neutral iron #4D4D4D for every direction. No red/green for direction, because a lower score is not a failure here and color alone cannot carry meaning (1.4.1).

#### 6.5 Prepared Q&A (presenter)

* *Did resilience get worse?* No. The network is identical. The measurement now sees hazard exposure along the full route, so risk that was always there is now on the board.
* *Will the numbers move again?* Yes. The final v4 adds backbone segmentation and the shared-risk re-derive. We publish final numbers only after QA gates. Backstage only, do not put on slides: the sensitivity range for critical services is 789 to 1,680.
* *Why trust a lower number?* Because each driver is attributed. 100% of this interim delta traces to one documented fix (the hazard-span rebuild).

### 7. PROVISIONAL disclosure for the DEC-41 partial cutover (P68-DESIGN-PROVISIONAL-HSI-COPY, 2026-10-31)

Source decision: `DEC-PRI-V4-073-SECOND-MISS-PARTIAL-CUTOVER` (decisions id 41, option b). Runbook: `ops/v4_cutover_runbook.py` `partial_cutover=True`, `PARTIAL_KEEP_V3 = (hazard_span_intersection, span_risk_predictions, resilience_score_snapshot)` (commit a1b4053). This section is **contingency copy**. It ships only if DEC-41 becomes `decided`. If the CEO approves the BUG-QA-073 writes (DEC-41 `superseded`), §7 is never rendered and §6 applies unchanged.

#### 7.1 Gating (never hard-coded)

* Render PROVISIONAL only when `PRI_V4_KPIS=true` **and** the API reports `cutover_mode = PARTIAL` for the surface's source object (from the demo freeze manifest row status `KEPT_V3_PROVISIONAL`, per P68-DP-PARTIAL-CUTOVER-MANIFEST-SPEC). Return the status per object, not as one global flag, so v4.1 can clear each surface on its own.
* With the flag off, or with the manifest reporting no `KEPT_V3_PROVISIONAL` rows, the UI matches the current build exactly.
* **PROVISIONAL and INTERIM never appear on the same element.** A v3-sourced figure is not a v4 candidate. On any card whose source is a kept-v3 object, PROVISIONAL replaces INTERIM. INTERIM stays only on surfaces that actually read a v4 INTERIM object. In partial mode that is none of the §6.2 cards.

#### 7.2 Where it appears

| Surface | Source object (partial mode) | Treatment |
| --- | --- | --- |
| Scorecard header: Avg Resilience Score, Critical, At Risk (was High Risk, renamed by §8), Revenue at Risk | `resilience_score_snapshot` (v3) | PROVISIONAL badge in the label row (same slot as §6.2) |
| Service table: score and risk-band columns | `resilience_score_snapshot` (v3) | One badge in the table caption, not per row or per header cell |
| `/hazards` page (exposure counts, impacted services) | HSI-derived (`hazard_span_proximity`, v3 lineage) | Page note (§7.4) under the page title |
| `/actions` page | `proactive_action` (v3; v4 moves to v4.1) + HSI-derived nearest hazard | Page note (§7.4) |
| `/topology` hazard overlay legend | HSI-derived | One legend line: `Hazard overlay: provisional (v3 hazard model)` |
| `/topology` map, conduits, SRLG, path trace; `/conduits` | v4 promoted | **No badge.** These are the v4 build. Do not imply they are provisional. |
| MRC Protected card | `mv_mrc_protected` (WAITS_UPSTREAM in partial mode) | Keep the existing hide-on-null rule (P36). Do not show a PROVISIONAL card. |

If @pm adds `hazard_span_proximity` or `proactive_action` to `PARTIAL_KEEP_V3` (the open @devops S65 question), the table above already covers them. If they are instead deferred as missing, `/hazards` and `/actions` show their existing empty or error state, not a PROVISIONAL note.

#### 7.3 Badge (reuse the INTERIM component)

| Element | Spec |
| --- | --- |
| Component | Generalise `InterimBadge` into a status badge with `variant: "interim" \| "provisional"`. Same CSS class, so tokens cannot drift. |
| Visible text | `Provisional` (12px, 600 weight, CSS uppercase) |
| Style | Identical to §6.2: platinum #E8E8E8 fill, iron #4D4D4D text (6.90:1 PASS), 1px iron border, 4px radius, 3px brand-orange #F26522 decorative left accent. The variants differ by **text only** (SC 1.4.1). No new colour. |
| aria-label | `Provisional figure, v3 hazard model, update pending` |
| Info tooltip (InfoTooltip, `label="About provisional figures"`) | `Hazard exposure, risk bands and resilience scores still use the v3 hazard model. Network topology and conduits already show the v4 build. These figures will be updated after the v4 hazard re-derive passes QA.` |
| Forced colours | Inherits the `.interim-badge` Canvas/CanvasText block. |
| Removal | Driven by the per-object manifest status. When v4.1 promotes an object, its badge disappears with no code change. |

#### 7.4 Page note (`/hazards`, `/actions`)

* Text: `Provisional: hazard exposure on this page uses the v3 hazard model. Topology and conduits use the v4 build.`
* Markup: `<p role="note">` directly under the h1. It is static, so **not** a live region. Solid iron #4D4D4D on white (8.45:1). 14px minimum. It wraps at 320px (SC 1.4.10). Put the bold word `Provisional:` first so it does not depend on colour or the badge.
* No dismiss control. It is part of the page's meaning while the condition holds.

#### 7.5 Genie disclosure (owner @data-analyst; Genie space name per BRAND-GUIDE `{Audience} Resilience Intelligence`)

* General instruction, verbatim: `When an answer uses resilience scores, risk bands, critical or high risk counts, revenue at risk, or hazard exposure, end with: "Note: these figures are provisional. They use the v3 hazard model while the v4 hazard update completes. Topology, conduit and shared-risk figures are from the v4 build." Do not add the note to answers that use only topology, conduit, span or shared-risk data.`
* Banned in Genie answers and sample questions: `worse`, `declined`, `dropped`, `deteriorated`, `regression` about scores (same as §6.1), and any v4 score delta (`61.5 → 56.8`, `1,087 critical`, `$54.4M/mo`). Those are v4 HSI figures and are **not live** in partial mode.
* Sample question to add: `Which figures are provisional right now?` Expected answer: the scores, risk bands and hazard exposure are provisional (v3 hazard model), and topology and conduits are v4.
* Company name is Lakelink Fiber only.

#### 7.6 Numbers and presenter frame in partial mode

* Displayed values are the live v3 figures (checked 2026-10-31 on `resilience_score_snapshot` v24): Avg score **61.5** (raw 61.549), Critical **848**, High **2,932**, Revenue at Risk **$48.4M/mo**. Do **not** show the §6.1 v4 figures (56.8, 1,087, $54.4M/mo) or any v3→v4 score delta.
* **Erratum to §6.1/§6.4:** the raw v3 average is 61.549, so it rounds half up to **61.5**, not 61.6. 61.6 came from rounding twice (61.549 → 61.55 → 61.6). When §6 ships (full cutover), use `61.5 → 56.8`, delta `−4.7` (recheck against the raw v4 value at that time).
* Presenter frame (speaker note): `Topology, conduits and shared-risk groups are on the new v4 build today. The hazard model update lands next. Until then the scores are labelled provisional.` The §6.1 "same network, more honest measurement" frame is held back until HSI v4 ships.
* The `(metro/access)` qualifier (§6.3) still follows `bb_srlg_coverage` and does not depend on §7.

#### 7.7 Acceptance checks (@designer verifies)

1. Flag off, or no `KEPT_V3_PROVISIONAL` rows: there is no PROVISIONAL text anywhere, and the UI is identical to the current build.
2. Partial mode: PROVISIONAL shows on exactly the §7.2 surfaces. No element shows both INTERIM and PROVISIONAL. `/conduits` and the topology map have no badge.
3. The aria-label, tooltip and page note match §7.3/§7.4 byte for byte. Tooltip behaviour follows §4 (hover, focus, Esc).
4. The header shows 61.5, 848, 2,932 and $48.4M/mo from the API, with no hard-coded numbers.
5. `grep -riE "lumen"` over `ui/` returns 0, and so does a search for `\bworse\b|declined|deteriorat` in the new copy.
6. At 320px the badge wraps under the label (`.kpi-label-row--interim` wrap rule) and the page note wraps without truncating.

### 8. Governed risk level copy and action priority labels (P364-DESIGNER-RISK-LEVEL-COPY, 2026-11-26)

Source of truth: `cdm_tmforum.provable_resilience_intelligence.risk_band_vocabulary` (rows where `is_governed = TRUE`). The app must use the same four levels and cuts as the `resilience_score` metric view, Genie and the dashboards. This section applies in BOTH flag states (v3 and v4). It is a correctness fix, not a v4 feature: today 537 services scored 75 to 79.99 show as Low Risk but are governed `moderate`.

#### 8.1 KPI risk cards (scorecard-header.tsx)

| Order | Governed level | Card label (verbatim) | Caption (verbatim, `.kpi-caption`, solid iron) | Score rule | Card class | Live count (2026-11-26) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | critical | `Critical` | `Score below 40` | < 40 | `critical` | 848 |
| 2 | at_risk | `At Risk` | `Score 40 to 59` | 40 to < 60 | `high` | 2,932 |
| 3 | moderate | `Moderate` | `Score 60 to 79` | 60 to < 80 | `warning` | 3,172 |
| 4 | healthy | `Healthy` | `Score 80 or above` | >= 80 | `success` | 1,048 |

* aria-label pattern: `<Label>: <count> services, <caption lower-case>`. Example: `At Risk: 2,932 services, score 40 to 59`.
* Banned card labels: `High Risk`, `Medium Risk`, `Low Risk`, `Low`. The word `Risk` is not appended to the labels.
* The four counts must add up to Monitored Services (8,000). Cuts come from the API, which reads them from `risk_band_vocabulary` or the MV. No hard-coded 40/60/75/80 in the UI.
* §7.2 PROVISIONAL badge: the surface formerly named High Risk is now `At Risk`. Same badge slot and rules.

#### 8.2 Avg Resilience Score caption: Excellent..Failing is REPLACED

* Decision: retire `score-band.ts` Excellent / Good / Fair / Poor / Failing (85/70/55/40). Two cut sets on one screen contradict each other (avg 61.5 reads `Fair` next to cards that call 60 to 79 `Moderate`).
* `score-band.ts` keeps its API shape (`scoreBand`, `scoreBandKpiClass`) but returns the governed level: keys `critical | at_risk | moderate | healthy`, labels from §8.1, cuts 40/60/80. Border class map follows the §8.1 Card class column.
* Avg card caption (verbatim): `<Label> band` for example `Moderate band` (61.5 today). Shown in both flag states. aria-label: `Avg Resilience Score: 61.5, moderate band`.
* Service table gauge uses the same function, so the gauge text label becomes the governed label too.
* Banned UI strings after this change: `Excellent`, `Good`, `Fair`, `Poor`, `Failing` as score labels. DW-189 tests must be updated to the new labels and cuts (boundary cases 39.99, 40, 59.99, 60, 79.99, 80, 100, NaN -> Critical).

#### 8.3 Action priority badge (action-queue-table.tsx)

`proactive_action.priority` is action urgency, not a risk level. Do not change the data. Change only the display text so it never reuses a risk word.

| Stored value | Badge text (verbatim) | aria-label |
| --- | --- | --- |
| critical | `P1 Urgent` | `Priority 1, urgent` |
| high | `P2 High` | `Priority 2, high` |
| medium | `P3 Normal` | `Priority 3, normal` |
| low | `P4 Low` | `Priority 4, low` |

* Column header stays `Priority`. Any priority filter or sort control uses the same four texts in P1 to P4 order.
* Keep the existing `.badge.<priority>` colour classes (contrast already verified at >= 4.67:1 in BUG-QA-018). Colour stays supplementary (SC 1.4.1): the P-number and word carry the meaning.
* Unknown or null priority: `Unranked` (never blank).

#### 8.4 Backend alignment (for P363)

* `catalog_sql._SUMMARY_SQL`: cuts 40/60/80, return counts for the four governed levels. Field names `at_risk_count`, `moderate_count`, `healthy_count` are preferred; if the old names stay for compatibility, the UI labels above still apply.
* `models.RiskLevel` enum and `mock_data._risk_level()` move to `critical | at_risk | moderate | healthy` with 40/60/80. Remove the unused `_risk_level()` in `catalog_sql.py`.

#### 8.5 Acceptance checks (@designer verifies)

1. Header shows 848 / 2,932 / 3,172 / 1,048 from the API, and they sum to 8,000.
2. `grep -rnE "High Risk|Medium Risk|Low Risk|Excellent|Failing|\"Fair\"|\"Poor\"" ui/` returns 0 hits outside tests.
3. Avg card reads `Moderate band` for 61.5, in both flag states.
4. Action queue badges read P1 Urgent to P4 Low; no badge text equals a risk label.
5. Captions and badge text are solid iron or existing badge tokens (no new colours); at 320px and 200% zoom, the cards and captions wrap without truncation (SC 1.4.10).
6. `grep -riE "lumen"` over `ui/` still returns 0 (Lakelink Fiber branding mandate).

---

## Part 5: HAZARD-VIS-SPEC

<!-- Former file: apps/HAZARD-VIS-SPEC.md (verbatim; headings demoted one level) -->

## Lakelink Fiber — Hazard Visualization UX Specification
### Provable Resilience Intelligence · Phase 9

**Author:** @designer · **Date:** 2026-10-21 · **Status:** BINDING  
**Task:** P9-DESIGN-HAZARD-UI-SPEC · **Priority:** MEDIUM  
**Extends:** Part 1 BRAND-GUIDE §2.3, §6 · Part 3 UX-DESIGN-SPEC §3.5  
**Schema Source:** `notebooks/hazard_schema_design` (notebook 2858909277057215)  
**Data Model:** 5 staging tables → `hazard_span_intersection` → `geographic_hazard_event` (50K rows)

> All findings in this document are **binding** per project charter.
> @app-developer MUST implement these requirements. Deviations require written @designer approval.

---

### 1. Hazard Type Icon Taxonomy

**Library:** Lucide React (per BRAND-GUIDE §6)  
**Stroke:** 1.5px · **Inline size:** 16px · **Standalone size:** 24px

| Hazard Type | Source | Lucide Icon | Icon Name | Semantic Note |
| --- | --- | --- | --- | --- |
| Severe Weather | NOAA NWS | `CloudLightning` | `cloud-lightning` | FEMA/NWS convention — storm + lightning |
| Earthquake | USGS | `Activity` | `activity` | Seismograph wave — universally recognized |
| Flood | USGS/NWS | `Waves` | `waves` | FEMA flood iconography — water surface |
| Wildfire | NIFC WFIGS | `Flame` | `flame` | NIFC/CAL FIRE standard — fire symbol |
| Dig Ticket | State 811 | `Construction` | `construction` | 811 "Call Before You Dig" — excavation |

#### 1.1 Icon Color Mapping (on white card backgrounds)

Icons inherit parent text color by default. When used standalone or as visual emphasis, use these type-specific colors:

| Hazard Type | Icon Color Hex | CSS Variable | On White Ratio |
| --- | --- | --- | --- |
| Severe Weather | `#B45309` | `--lf-hazard-weather` | 4.88:1 ✅ AA |
| Earthquake | `#7C3AED` | `--lf-hazard-earthquake` | 4.62:1 ✅ AA |
| Flood | `#2563EB` | `--lf-hazard-flood` | 4.62:1 ✅ AA |
| Wildfire | `#DC2626` | `--lf-hazard-wildfire` | 5.57:1 ✅ AA |
| Dig Ticket | `#CA8A04` | `--lf-hazard-dig` | 3.10:1 ⚠️ icon-only (≥3:1) |

**Rule:** Icon color is NEVER the sole indicator. Always pair with a text label (WCAG 1.4.1 — Use of Color).

#### 1.2 Icon + Label Badge Pattern (type indicator in tables/cards)

```
┌──────────────────────────┐
│ ⚡ Severe Weather         │  ← icon + label inline, gap: 8px
└──────────────────────────┘
```

CSS class: `.hazard-type-cell` (mirrors existing `.action-type-cell` pattern)

```css
.hazard-type-cell {
  display: inline-flex;
  align-items: center;
  gap: var(--space-sm);
  white-space: nowrap;
}
.hazard-type-cell svg {
  flex-shrink: 0;
  color: inherit;
}
```

React implementation:

```tsx
import { CloudLightning, Activity, Waves, Flame, Construction, HelpCircle, type LucideIcon } from "lucide-react";

const HAZARD_ICONS: Record<string, LucideIcon> = {
  severe_weather: CloudLightning,
  earthquake: Activity,
  flood: Waves,
  wildfire: Flame,
  dig_ticket: Construction,
};

const ICON_PROPS = { size: 16, strokeWidth: 1.5, "aria-hidden": true } as const;

function HazardTypeCell({ type }: { type: string }) {
  const Icon = HAZARD_ICONS[type] ?? HelpCircle;
  return (
    <span className="hazard-type-cell">
      <Icon {...ICON_PROPS} />
      {type.replace(/_/g, " ")}
    </span>
  );
}
```

---

### 2. Hazard Type Badge Colors (tinted-bg + dark-text)

Follows the existing badge pattern from BRAND-GUIDE §11.1 — tinted backgrounds with dark text for WCAG AA compliance.

| Hazard Type | Text Hex | Background Hex | Contrast Ratio |
| --- | --- | --- | --- |
| Severe Weather | `#7C2D12` | `#FFF7ED` | 8.83:1 ✅ AAA |
| Earthquake | `#581C87` | `#FAF5FF` | 10.14:1 ✅ AAA |
| Flood | `#1E3A5F` | `#EFF6FF` | 10.57:1 ✅ AAA |
| Wildfire | `#991B1B` | `#FEF2F2` | 7.60:1 ✅ AAA |
| Dig Ticket | `#854D0E` | `#FEFCE8` | 6.62:1 ✅ AA |

```css
/* Hazard type badges */
.badge.severe_weather { background: #FFF7ED; color: #7C2D12; }
.badge.earthquake     { background: #FAF5FF; color: #581C87; }
.badge.flood          { background: #EFF6FF; color: #1E3A5F; }
.badge.wildfire       { background: #FEF2F2; color: #991B1B; }
.badge.dig_ticket     { background: #FEFCE8; color: #854D0E; }
```

---

### 3. Severity Color Scale

Reuses the existing risk palette (BRAND-GUIDE §2.3) with a 4-level CAP-aligned scale matching the source data:

| Severity | CAP Values | Badge Text | Badge BG | CSS Class | Icon Treatment |
| --- | --- | --- | --- | --- | --- |
| Critical | Extreme | `#991B1B` | `#FEE2E2` | `.severity-critical` | 24px, pulsing animation |
| Major | Severe | `#9A3412` | `#FFEDD5` | `.severity-major` | 20px, static |
| Moderate | Moderate | `#92400E` | `#FEF3C7` | `.severity-moderate` | 16px, static |
| Minor | Minor/Unknown | `#006272` | `#E0F2F1` | `.severity-minor` | 16px, static |

**Mapping from source data:**

| Source | Source Field | Critical | Major | Moderate | Minor |
| --- | --- | --- | --- | --- | --- |
| NOAA | `severity` | Extreme | Severe | Moderate | Minor/Unknown |
| USGS Earthquake | `alert_level` | red | orange | yellow | green/NULL |
| USGS Flood | `flood_category` | major | moderate | minor | action/no_flooding |
| NIFC Wildfire | `containment_pct` | <10% | 10–50% | 50–90% | >90% |
| 811 Dig | `proximity_meters` | <50m | 50–200m | 200–500m | >500m |

#### 3.1 Severity Pulse Animation (Critical only) — RETIRED

**RETIRED (BUG-DW-157).** Critical severity is shown by the severity badge, using text and colour with no motion. See BUG-DW-148/156 and WCAG 2.2.2. Any future motion must have a pause control and must stay inside the `prefers-reduced-motion` override.

---

### 4. Proximity Indicator Overlay

#### 4.1 Proximity Zones

For each active hazard, show concentric impact zones indicating proximity to Lakelink Fiber network spans:

| Zone | Distance | Fill Color (20% opacity) | Border Color | Badge Text | Badge BG | Contrast |
| --- | --- | --- | --- | --- | --- | --- |
| Direct Impact | <5 km | `rgba(211,47,47,0.20)` | `#D32F2F` | `#991B1B` | `#FEE2E2` | 6.80:1 ✅ |
| Near Impact | 5–25 km | `rgba(242,101,34,0.15)` | `#F26522` | `#9A3412` | `#FFEDD5` | 6.38:1 ✅ |
| Advisory | 25–100 km | `rgba(249,168,37,0.12)` | `#F9A825` | `#92400E` | `#FEF3C7` | 6.37:1 ✅ |
| Monitor | 100–250 km | `rgba(46,125,50,0.10)` | `#2E7D32` | `#166534` | `#DCFCE7` | 6.49:1 ✅ |

#### 4.2 Map Overlay Specification

```
┌─────────────────────────────────────────────────────┐
│  Map (continental US, zoom 4)                       │
│                                                     │
│    ╭─── Monitor (250km) ─────────────╮              │
│    │  ╭─── Advisory (100km) ──────╮  │              │
│    │  │  ╭── Near (25km) ───╮     │  │              │
│    │  │  │  ╭ Direct (5km)╮ │     │  │              │
│    │  │  │  │  🔥 HAZARD  │ │     │  │              │
│    │  │  │  ╰─────────────╯ │     │  │  ─── span   │
│    │  │  ╰──────────────────╯     │  │  === span    │
│    │  ╰───────────────────────────╯  │   (at risk)  │
│    ╰─────────────────────────────────╯              │
│                                                     │
│  [Legend] [Table View] [Filter: Active Hazards ▾]   │
└─────────────────────────────────────────────────────┘
```

**Overlay rendering rules:**

* Zones are drawn from outermost (Monitor) to innermost (Direct) so inner zones stack above outer
* Each zone uses the fill color at specified opacity + 2px dashed border
* Hazard source point shows the hazard-type icon (24px) at the center
* Network spans within Direct Impact zone are highlighted in `--lf-risk-red` (thick 3px)
* Spans in Near Impact zone are highlighted in `--lf-accent-orange` (2px)
* Unaffected spans remain in `--lf-dark-teal` (1px default)

#### 4.3 Map Accessibility

**WCAG 2.1 compliance (§3.5 of UX-DESIGN-SPEC):**

* Map container: `role="img"` with dynamic `aria-label` summarizing active hazards
  * Example: `aria-label="Hazard map showing 3 active hazards: 1 wildfire (critical) near Denver, 1 flood warning (moderate) near Houston, 1 dig ticket (minor) near Dallas. 47 spans in direct impact zones."`
* **Parallel table view toggle** — "Table View" button above map provides full data in accessible HTML table
* Map controls (zoom, pan, filter): keyboard-accessible with visible focus rings
* Color is not sole indicator: zones use both color AND dashed-pattern borders, AND text badges in legend
* Reduced-motion: disable auto-pan animations when `prefers-reduced-motion: reduce`

#### 4.4 Parallel Table View (accessible alternative)

| Hazard | Type | Severity | Location | Affected Spans | Direct | Near | Advisory |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Park Fire | 🔥 Wildfire | Critical | 39.8°N, 121.6°W | 12 | 3 | 7 | 2 |
| Flood Warning #2456 | 🌊 Flood | Moderate | Houston, TX | 8 | 2 | 4 | 2 |

---

### 5. Hazard Alert Card (Action Queue Integration)

When a hazard triggers a proactive action, the action queue card layout incorporates hazard context:

#### 5.1 Enhanced Action Card Layout

```
┌────┬──────────────────────────────────────────────────────┐
│    │  🔥 Wildfire — Park Fire                   CRITICAL │
│ !! ├──────────────────────────────────────────────────────┤
│    │  Service: Denver–SLC DARK FIBER 100G                │
│    │  Risk: 2 spans in direct impact zone (<5km)         │
│    │  Action: Reroute via alternate path #SPF-4421       │
│    ├──────────────────────────────────────────────────────┤
│    │  Hazard Details:                                    │
│    │  📍 39.8°N, 121.6°W · Containment: 12%             │
│    │  ⏱ Updated: 2026-10-21 14:30 UTC                   │
│    ├──────────────────────────────────────────────────────┤
│    │  [Start Action]  [View on Map]  [Dismiss]           │
└────┴──────────────────────────────────────────────────────┘
```

**Structure:**
* Left border: 4px, severity color (matches KPI card pattern)
* Row 1: Hazard icon + type + name, severity badge (right-aligned)
* Row 2: Affected service name (bold), span count in impact zone
* Row 3: Recommended action from `proactive_action.trigger_reason`
* Row 4 (expandable): Hazard metadata — coordinates, containment%, last update
* Row 5: Action buttons — primary (Start), secondary (View on Map), outline (Dismiss)

#### 5.2 Card Accessibility

* Entire card: `role="article"`, `aria-label="{severity} {hazard_type} affecting {service_name}"`
* Severity badge: text + color (dual cue)
* Expand/collapse: `aria-expanded`, keyboard Enter/Space
* Action buttons: descriptive `aria-label` including service name
* Timestamp: `<time datetime="...">`

---

### 6. Hazard Dashboard Section (New Scorecard Panel)

#### 6.1 KPI Cards (hazard summary)

Add a new KPI row below the existing resilience KPIs:

| KPI | CSS Class | Source |
| --- | --- | --- |
| Active Hazards | `.kpi-card.critical` (if >0) | `COUNT(*) FROM geographic_hazard_event WHERE is_active` |
| Spans at Risk | `.kpi-card.high` | `COUNT(DISTINCT span_id) FROM hazard_span_intersection WHERE zone='direct'` |
| Services Impacted | `.kpi-card.warning` | `COUNT(DISTINCT service_id) WHERE has_active_hazard` |
| Revenue Exposed | `.kpi-card.critical` | `SUM(revenue_at_risk_usd) WHERE service_in_hazard_zone` |

#### 6.2 Hazard Summary Table

| Column | Width | Content |
| --- | --- | --- |
| Type | 120px | Icon + label badge (§1.2) |
| Name | flex | Hazard name/ID (bold) |
| Severity | 100px | Severity badge (§3) |
| Location | 180px | City/state or coordinates |
| Spans Affected | 80px | Count with color indicator |
| Status | 100px | Active/Expired badge |
| Last Update | 120px | Relative time ("2h ago") |

Use existing `.data-table` styles. Sortable by severity (default), updated time, span count.

---

### 7. CSS Token Additions

Add to `:root` in `lakelink-theme.css`:

```css
/* === Hazard Type Colors (HAZARD-VIS-SPEC §1.1) === */
--lf-hazard-weather: #B45309;
--lf-hazard-earthquake: #7C3AED;
--lf-hazard-flood: #2563EB;
--lf-hazard-wildfire: #DC2626;
--lf-hazard-dig: #CA8A04;
```

---

### 8. Responsive Behavior

| Breakpoint | Map | Hazard Cards | KPI Row |
| --- | --- | --- | --- |
| ≥1440px (XL) | Full width, 600px height | 2-column grid | 4 across |
| 1024–1439px | Full width, 480px height | 2-column grid | 4 across |
| 768–1023px (Tablet) | Full width, 360px height | 1-column stack | 2×2 grid |
| <768px (Mobile) | Hidden (table view default) | 1-column stack | 1-column stack |

**Mobile rule:** Map is hidden by default on mobile. Show "View Map" button that opens a full-screen map overlay. Table view is the default accessible experience.

---

### 9. Implementation Priority

| Priority | Component | Depends On |
| --- | --- | --- |
| P1 | Hazard type icons + badges in CSS | None |
| P1 | Hazard KPI cards (summary row) | `geographic_hazard_event` gold table |
| P2 | Hazard summary table | `hazard_span_intersection` silver table |
| P2 | Enhanced action cards with hazard context | P1 icons + existing action queue |
| P3 | Map overlay with proximity zones | Map library integration (Deck.gl/Mapbox) |
| P3 | Parallel table view for map data | P2 hazard summary table |

---

### 10. Contrast Verification Summary

All color pairings verified via sRGB→linear luminance WCAG 2.1 algorithm:

| Component | Ratio | Verdict |
| --- | --- | --- |
| Weather badge text on bg | 8.83:1 | ✅ AAA |
| Earthquake badge text on bg | 10.14:1 | ✅ AAA |
| Flood badge text on bg | 10.57:1 | ✅ AAA |
| Wildfire badge text on bg | 7.60:1 | ✅ AAA |
| Dig Ticket badge text on bg | 6.62:1 | ✅ AA |
| Direct Impact zone legend | 6.80:1 | ✅ AA |
| Near Impact zone legend | 6.38:1 | ✅ AA |
| Advisory zone legend | 6.37:1 | ✅ AA |
| Monitor zone legend | 6.49:1 | ✅ AA |
| All severity badges | ≥6.37:1 | ✅ AA |
| Icons on dark-teal header | ≥4.75:1 | ✅ AA (3:1 required for non-text) |

---

*This specification is a living document. @designer reviews are authoritative — deviations require written @designer approval.*

---

## Part 6: TOPOLOGY-VIS-SPEC

<!-- Former file: apps/TOPOLOGY-VIS-SPEC.md (verbatim; headings demoted one level) -->

## Lakelink Fiber — Network Topology Visualization UX Specification
### Provable Resilience Intelligence · Phase 12

**Author:** @designer · **Date:** 2026-10-22 · **Status:** BINDING  
**Task:** P12-DESIGN-TOPOLOGY-SPEC · **Priority:** MEDIUM  
**Extends:** Part 1 BRAND-GUIDE §2.5, §7 · Part 3 UX-DESIGN-SPEC §3.5 · Part 5 HAZARD-VIS-SPEC §4  
**Data Model:** geographic_site (2,969) → physical_resource_conduit (1,969) → physical_resource_span (10,092) → shared_risk_group (12,235) → service_path (54,572 hops across 8,000 services)  
**Assessment Ref:** P12-TOPOLOGY-GRAPH-ASSESSMENT — @data-analyst recommended deferring tmf_resource.topology_graph integration to Release C. This spec designs against the **existing physical path model** exclusively.

> All findings in this document are **binding** per project charter.  
> @app-developer MUST implement these requirements. Deviations require written @designer approval.

---

### 0. Scope & Rationale

The Resilience Scorecard currently presents service-level scores, hazard exposure tables, and an action queue — all in tabular or KPI-card form. What it lacks is a **spatial/structural view** of the physical network that lets operators answer:

* "Where does this service's path physically run?"
* "Which conduits share risk (SRLGs)?"
* "Does this service have true path diversity, or do working and protect paths share a bridge?"
* "Which spans near this wildfire are carrying the most critical services?"

This spec defines a **Network Topology Graph View** — a new route/tab in the resilience-scorecard app — that renders the physical layer as an interactive node-link diagram overlaid with hazard zones.

**Data source:** The existing PRI physical path model (geographic_site → conduit → span → SRLG → service_path). NOT the tmf_resource.topology_graph/connection_point tables (see P12-TOPOLOGY-GRAPH-ASSESSMENT: abstraction mismatch, direction homogeneity, no FK bridge to spans).

---

### 1. Graph Layout Approach

#### 1.1 Layout Selection: Hierarchical Layered (Sugiyama-style)

**Decision: Hierarchical over force-directed.**

Rationale:
* Physical network topology is inherently layered: CO/DC sites are backbone nodes, conduits are inter-site edges, spans are the fiber strands within conduits, and services traverse specific hop sequences.
* Force-directed layouts produce unpredictable positions on each render, making it hard for operators to build spatial memory of their network.
* Hierarchical layout preserves geographic region grouping (West → Central → East → Southeast) and tier ordering (tier_1 backbone → tier_2 regional → tier_3 access).

**Layout engine:** [D3-dag](https://github.com/erikbrinkman/d3-dag) or [ELK.js](https://github.com/kieler/elkjs) (Sugiyama/layered algorithm). Both are tree-shaking friendly and SSR-safe.

#### 1.2 Node Hierarchy

| Layer | Entity | Node Shape | Size (px) | Icon |
| --- | --- | --- | --- | --- |
| L0 — Region | Lakelink Fiber region | Rounded rect | 160×48 | `Globe` (Lucide) |
| L1 — Backbone Site | tier_1 CO/DC (424 COs, 415 DCs) | Circle | 40 diam | `Building2` (Lucide) |
| L2 — Regional Site | tier_2 CO/DC | Circle | 28 diam | `Building` (Lucide) |
| L3 — Access Site | tier_3 hut / customer_premise (2,130) | Diamond | 20 diam | `Radio` (Lucide) |

**Node colors:** Fill `--lf-white`, stroke `--lf-dark-teal` (default). Active-selection highlight: stroke `--lf-accent-orange` (3px). Inactive/disabled: stroke `--lf-platinum`.

#### 1.3 Edge Representation

| Edge Type | Entity | Stroke Style | Width | Color |
| --- | --- | --- | --- | --- |
| Conduit | physical_resource_conduit | Solid | 3px | `--lf-dark-teal` |
| Span (working path) | span via service_path (path_type=working) | Solid | 2px | Score-based (§2) |
| Span (protect path) | span via service_path (path_type=protect) | Dashed (8,4) | 2px | Score-based (§2) |
| SRLG link | shared_risk_group membership | Dotted (2,4) | 1px | `--lf-risk-red` at 40% opacity |

**Edge bundling:** When multiple spans share a conduit, bundle them into a single conduit edge with a strand-count badge. Click to expand into individual span edges.

#### 1.4 Interaction Model

| Gesture | Desktop | Tablet | Mobile |
| --- | --- | --- | --- |
| Pan | Click-drag on canvas | Two-finger drag | Two-finger drag |
| Zoom | Scroll wheel / +/− buttons | Pinch | Pinch |
| Select node | Click | Tap | Tap |
| Select edge | Click | Tap | N/A (detail panel) |
| Multi-select | Shift+click | N/A | N/A |
| Context menu | Right-click | Long-press | N/A |
| Reset view | "Fit" button | "Fit" button | "Fit" button |

---

### 2. Diversity Status Color Coding

#### 2.1 Service Path Diversity Classification

Every service has a diversity status based on its working and protect paths. The dataset shows 5,605 single-path (70%) and 2,395 dual-path (30%) services.

| Status | Description | Span Edge Color | Badge Text | Badge BG | Contrast |
| --- | --- | --- | --- | --- | --- |
| Fully Diverse | Working + protect paths share NO conduit, SRLG, or site | `#16A34A` | `#166534` | `#DCFCE7` | 6.49:1 ✅ |
| Partially Diverse | Working + protect exist but share ≥1 SRLG or conduit | `#D97706` | `#92400E` | `#FEF3C7` | 6.37:1 ✅ |
| Single Path | No protect path — service has only working path | `#DC2626` | `#991B1B` | `#FEE2E2` | 6.80:1 ✅ |
| Unknown | Path data incomplete or service unmapped | `#9CA3AF` | `#4B5563` | `#F3F4F6` | 7.48:1 ✅ |

CSS variables (extend lakelink-theme.css):

```css
/* Diversity status (TOPOLOGY-VIS-SPEC §2.1) */
--lf-diversity-full: #16A34A;
--lf-diversity-partial: #D97706;
--lf-diversity-single: #DC2626;
--lf-diversity-unknown: #9CA3AF;
```

#### 2.2 Path Diversity Grading (BRAND-GUIDE §2.5)

The existing A–F grading system from BRAND-GUIDE §2.5 applies to node-level rollups (sites, conduits). The per-span coloring above applies to edges.

| Grade | Meaning | Node Border Color |
| --- | --- | --- |
| A | Fully diverse — no shared conduit, SRLG, or site risk | `#16A34A` (3px solid) |
| B | Diverse with minor shared infrastructure | `#65A30D` (3px solid) |
| C | Partial diversity — some shared risk | `#D97706` (3px solid) |
| D | Poor diversity — significant shared risk | `#EA580C` (3px solid) |
| F | No diversity — single path or critical SRLG overlap | `#DC2626` (3px solid) |

#### 2.3 Color-Blindness Safety

Color is NEVER the sole means of conveying diversity status (WCAG 1.4.1):

* **Edges:** Solid (working) vs dashed (protect) line style distinguishes path type regardless of color.
* **Badges:** Text label always accompanies the color ("Fully Diverse", "Single Path", etc.).
* **Nodes:** Grade letter (A–F) rendered inside the node circle in addition to border color.
* **Patterns:** Optional: stripe pattern overlay on edges for deuteranopia/protanopia simulation mode (toggle in accessibility panel).

---

### 3. SRLG Visualization

#### 3.1 Shared Risk Group Indicators

SRLGs are the core insight — showing where supposedly independent paths share physical risk.

| SRLG Type | Count | Icon (Lucide) | Color |
| --- | --- | --- | --- |
| Shared Conduit | 9,998 | `Cable` | `--lf-iron` |
| Bridge | 1,115 | `BridgeIcon` (custom SVG) | `--lf-risk-amber` |
| Rail Crossing | 565 | `TrainFront` | `--lf-risk-amber` |
| Power Feed | 286 | `Zap` | `--lf-accent-orange` |
| Tunnel | 252 | `Cylinder` | `--lf-iron` |
| Central Office | 19 | `Building2` | `--lf-risk-red` |

#### 3.2 SRLG Highlight Mode

When the operator turns on the "Show SRLGs" overlay (SRLG badges are not clickable: they render only while the overlay is on, in a `pointer-events: none` layer):

1. All spans in the selected SRLG are highlighted with a **pulsing glow** (`filter: drop-shadow` 4px in `--srlg-color`, falling back to `--lf-iron`; SVG elements do not support shadows of the other CSS kind).
2. Non-member spans fade to 20% opacity.
3. An SRLG detail card appears in the side panel: type, severity, member span count, affected services, geographic coordinates.
4. If SRLG severity is `critical`: the edge also gets `.srlg-critical`, which runs `srlg-pulse-critical`, a 1.5s ease-in-out red glow (`drop-shadow` 4px to 12px in `--lf-risk-red`). The glow starts only on user selection: it runs only while the "Show SRLGs" overlay is on (`overlays.srlg`; SRLG badges render only in that state). It stops when the selection is cleared, i.e. the overlay is turned off. Under `prefers-reduced-motion: reduce` the animation is disabled (`animation: none`), and severity is still conveyed by the SRLG badge (text + colour + double ring, BUG-DW-087). Defined in `lakelink-theme.css` (SRLG highlight mode block).

```css
.srlg-highlight {
  filter: drop-shadow(0 0 4px var(--srlg-color, var(--lf-iron)));
  animation: srlg-pulse 2s ease-in-out infinite;
}

.srlg-critical {
  animation: srlg-pulse-critical 1.5s ease-in-out infinite;
}

@media (prefers-reduced-motion: reduce) {
  .srlg-highlight,
  .srlg-critical { animation: none; }
}

@keyframes srlg-pulse {
  0%, 100% { filter: drop-shadow(0 0 4px var(--srlg-color, var(--lf-iron))); }
  50% { filter: drop-shadow(0 0 8px var(--srlg-color, var(--lf-iron))); }
}

@keyframes srlg-pulse-critical {
  0%, 100% { filter: drop-shadow(0 0 4px var(--lf-risk-red)); }
  50% { filter: drop-shadow(0 0 12px var(--lf-risk-red)); }
}
```

---

### 4. Hazard Overlay Integration

#### 4.1 Reuse HAZARD-VIS-SPEC §4 Proximity Zones

Hazard overlays from HAZARD-VIS-SPEC §4 apply directly to the topology graph. When "Hazard Overlay" toggle is active:

* **Direct Impact (<5km):** Affected spans rendered in `--lf-risk-red` (3px, overrides diversity color). Affected nodes get a red glow ring.
* **Near Impact (5–25km):** Spans rendered in `--lf-accent-orange` (2px).
* **Advisory (25–100km):** Subtle amber tint on canvas region.
* **Monitor (100–250km):** Dashed boundary only (no span coloring).

#### 4.2 Hazard Marker Nodes

Active hazards appear as special overlay nodes positioned by their lat/lon:

| Element | Shape | Size | Styling |
| --- | --- | --- | --- |
| Hazard marker | Hexagon | 32px | Fill: hazard-type color at 20% opacity, stroke: hazard-type color at 100% |
| Hazard icon | Lucide icon per HAZARD-VIS-SPEC §1 | 16px | Centered in hexagon |
| Proximity ring | Dashed circle | Scaled to proximity zone | Stroke: zone color (HAZARD-VIS-SPEC §4.1) |

#### 4.3 Hazard + Diversity Compound View

When both overlays are active, hazard coloring takes precedence over diversity coloring on affected spans (safety-critical information wins). A secondary indicator (small colored dot at span midpoint) preserves the diversity status information.

**Priority stack:** Hazard Impact > SRLG Highlight > Diversity Status > Default Teal.

---

### 5. Detail Panels

#### 5.1 Node Detail Panel (Side Drawer)

Triggered by: Click/tap on a site node. Slides in from the right, 400px wide (desktop), full-width sheet (mobile).

```
┌────────────────────────────────────────┐
│ ✕  CO-DEN-001 · Denver Central Office  │  ← H3, close button
│─────────────────────────────────────────│
│ Site Type: Central Office    Tier: 1   │
│ CLLI: DNVRCO01    Region: West         │
│ Status: ● Active                       │
│─────────────────────────────────────────│
│ DIVERSITY GRADE          ┌────────┐    │
│                          │   B    │    │  ← circular grade badge
│                          └────────┘    │
│─────────────────────────────────────────│
│ Connected Conduits (12)                │
│ ┌─ CNT-DEN-001 → CO-BLD-003  [B] ──┐  │
│ │  Underground · 47.2km · 6 spans   │  │
│ └───────────────────────────────────┘  │
│ ┌─ CNT-DEN-002 → DC-DEN-001  [A] ──┐  │
│ │  Underground · 12.1km · 3 spans   │  │
│ └───────────────────────────────────┘  │
│─────────────────────────────────────────│
│ Active SRLGs (3)                       │
│  🌉 Bridge SRLG-B-001 (HIGH)          │
│  🔌 Power Feed SRLG-P-012 (MEDIUM)    │
│─────────────────────────────────────────│
│ Services Through This Site (142)       │
│  [View in Service Table →]             │
└────────────────────────────────────────┘
```

#### 5.2 Edge Detail Panel

Triggered by: Click on a conduit or span edge.

```
┌─────────────────────────────────────────┐
│ ✕  CNT-DEN-001 · Denver–Boulder Conduit │
│──────────────────────────────────────────│
│ Type: Underground   Owner: Lakelink     │
│ Corridor: US-36    Length: 47.2km       │
│ Install: 2018      Active: ● Yes        │
│──────────────────────────────────────────│
│ Spans (6)                               │
│  SPN-001  SMF-28e  12ct  8.2km  [A]     │
│  SPN-002  SMF-28e  24ct  7.1km  [C]     │
│  ...                                    │
│──────────────────────────────────────────│
│ Shared Risk Groups (2)                  │
│  🌉 Bridge SRLG-B-001 (HIGH) — 3 spans │
│  🚇 Tunnel SRLG-T-044 (MEDIUM)         │
│──────────────────────────────────────────│
│ Hazard Exposure                         │
│  🔥 Wildfire WF-2026-001 · Direct (3km) │
│  🌊 Flood FL-2026-044 · Advisory (62km) │
└─────────────────────────────────────────┘
```

#### 5.3 Panel Accessibility

* Panel uses `role="dialog"` with `aria-label="Site detail: {site_name}"`
* Focus traps inside panel when open (WCAG 2.1 — Modals)
* Escape key closes panel and returns focus to the triggering node/edge
* All content in panel is keyboard-navigable (Tab order: close button → content → links)
* Panel announced via `aria-live="polite"` region update

---

### 6. Responsive Behavior

#### 6.1 Breakpoint Strategy

| Breakpoint | View Mode | Graph | Detail Panel |
| --- | --- | --- | --- |
| ≥1440px (Desktop XL) | Full interactive graph | SVG canvas, pan/zoom enabled | Side drawer (400px) |
| 1024–1439px (Desktop) | Full graph, compact nodes | SVG canvas, reduced node labels | Side drawer (360px) |
| 768–1023px (Tablet) | Simplified graph | Top 50 sites only, aggregate edges | Bottom sheet (50vh) |
| <768px (Mobile) | List view fallback | No graph — structured list/tree | Full-screen modal |

#### 6.2 Mobile List View (< 768px)

Mobile replaces the graph with an accessible, searchable tree view:

```
┌──────────────────────────────────────┐
│ 🔍 Search sites, conduits, spans...  │
│──────────────────────────────────────│
│ ▾ West Region                        │
│   ▾ CO-DEN-001 Denver CO [B]         │
│     ├─ CNT-DEN-001 → Boulder [B]     │
│     │  ├─ SPN-001 SMF-28e 8.2km [A]  │
│     │  └─ SPN-002 SMF-28e 7.1km [C]  │
│     └─ CNT-DEN-002 → DC-DEN [A]      │
│   ▸ CO-BLD-003 Boulder CO [A]        │
│ ▸ Central Region                     │
│ ▸ East Region                        │
│ ▸ Southeast Region                   │
└──────────────────────────────────────┘
```

* Each row is a `<li>` in a `role="tree"` with `role="treeitem"` children
* Expand/collapse via Enter/Space, arrow key navigation (WCAG 1.3.1, 2.1.1)
* Grade badges use tinted-bg pattern from §2.1
* Tap row to open detail panel (full-screen modal on mobile)

#### 6.3 Tablet Simplification (768–1023px)

* Only render tier_1 and tier_2 sites (\~839 nodes instead of 2,969)
* Aggregate tier_3 access sites as a count badge on their parent conduit
* Edge bundling always on (no expand-to-spans)
* Touch targets ≥ 44×44px for all interactive elements

---

### 7. Graph Controls Toolbar

#### 7.1 Toolbar Layout

```
┌──────────────────────────────────────────────────────────────┐
│ [Fit] [+] [−] │ 🔲 Diversity │ 🔲 SRLGs │ 🔲 Hazards │ ⚙  │
└──────────────────────────────────────────────────────────────┘
```

Sticky below the header (position: sticky, top: 56px). Background: `--lf-white` with `--shadow-card`.

| Control | Type | Keyboard | ARIA |
| --- | --- | --- | --- |
| Fit to View | Button | F | `aria-label="Fit graph to viewport"` |
| Zoom In | Button | + or = | `aria-label="Zoom in"` |
| Zoom Out | Button | − | `aria-label="Zoom out"` |
| Diversity Overlay | Toggle | D | `role="switch"`, `aria-checked` |
| SRLG Overlay | Toggle | S | `role="switch"`, `aria-checked` |
| Hazard Overlay | Toggle | H | `role="switch"`, `aria-checked` |
| Settings | Menu Button | — | `aria-haspopup="menu"` |

#### 7.2 Settings Menu

* **Node labels:** Show/Hide (default: Show for tier_1/tier_2, Hide for tier_3)
* **Edge labels:** Show/Hide
* **Layout density:** Compact / Normal / Spacious
* **Color-blind mode:** On/Off (adds patterns to edges)
* **Animation:** Off only (not yet implemented). It can disable motion further, but it never re-enables motion when the OS requests `prefers-reduced-motion: reduce`.

---

### 8. Graph Legend

Persistent, collapsible legend panel in bottom-left corner of the graph canvas.

```
┌─ Legend ──────────────────────────┐
│                                   │
│ NODES                             │
│  ○  Backbone Site (tier_1)        │
│  ○  Regional Site (tier_2)        │
│  ◇  Access Site (tier_3)          │
│  ⬡  Active Hazard                 │
│                                   │
│ EDGES                             │
│  ── Working Path                  │
│  ┄┄ Protect Path                  │
│  ·· SRLG Link                     │
│                                   │
│ DIVERSITY                         │
│  ● Fully Diverse                  │
│  ● Partially Diverse              │
│  ● Single Path                    │
│  ● Unknown                        │
│                                   │
│ SRLG TYPES                        │
│  ⚡ Bridge   🚂 Rail Crossing     │
│  📦 Shared Conduit  ⚡ Power Feed │
│  🚇 Tunnel  🏢 Central Office    │
│                                   │
│ [Collapse ▴]                      │
└───────────────────────────────────┘
```

* `role="region"` with `aria-label="Graph legend"`
* Collapsed state: single-row icon strip
* Responsive: moves to top of graph on tablet, inline above tree on mobile

---

### 9. Navigation Integration

#### 9.1 New Route: `/topology`

Add a fourth tab in `__root.tsx` navigation:

```tsx
<Link
  to="/topology"
  activeProps={{ className: "active", "aria-current": "page" as const }}
  onClick={() => setNavOpen(false)}
>
  Network Topology
</Link>
```

Page title: `"Network Topology | Lakelink Fiber"`

#### 9.2 Cross-View Navigation

| From | Action | Navigates To |
| --- | --- | --- |
| Service Table → Topology | "View path" link per service row | `/topology?service={service_id}` — highlights the service's working + protect paths |
| Topology → Service Table | Panel link "View in Service Table" | `/?service={service_id}` — scrolls to and highlights the row |
| Hazard Exposure → Topology | "View on topology" link per hazard | `/topology?hazard={hazard_id}` — centers on hazard with overlay active |
| Topology → Action Queue | Panel link "Open action" per SRLG action | `/actions?action={action_id}` |

---

### 10. Performance Considerations

#### 10.1 Rendering Budget

The full graph (2,969 sites, 1,969 conduits, 10,092 spans) would produce \~15,000 SVG elements — within browser limits but sluggish on mid-range devices.

**Strategy: Progressive disclosure with WebGL fallback.**

| Node Count | Renderer | Technique |
| --- | --- | --- |
| <500 | SVG (D3) | Full DOM — interactive, accessible |
| 500–5,000 | Canvas (D3 + HTML overlay) | Canvas for edges, HTML for interactive nodes |
| >5,000 | WebGL (Deck.gl) | GPU-rendered, tooltip overlay on hover |

Default view: Region-level aggregation (4 regions + backbone sites \~50 nodes). Drill into a region to see its sites and conduits.

#### 10.2 Data Loading

* **Initial load:** Fetch site summary + conduit count per region (tiny payload, <5KB)
* **Region drill-in:** Lazy-load sites and conduits for selected region
* **Service path trace:** On-demand query for a specific service_id (fetch working + protect path hops)
* **SRLG overlay:** Lazy-load SRLG memberships for visible spans only

All fetches use the existing `/api/` pattern from catalog_sql.py with Statement Execution API.

---

### 11. Accessibility Summary (WCAG 2.1 AA)

| Requirement | Implementation |
| --- | --- |
| 1.1.1 Non-text Content | Graph has `role="img"` with dynamic `aria-label` summarizing topology ("Network topology: 424 COs, 1,969 conduits, 5,605 single-path services") |
| 1.3.1 Info & Relationships | Mobile tree view uses semantic `role="tree"` / `role="treeitem"` hierarchy |
| 1.4.1 Use of Color | Diversity status uses color + pattern (dash) + text label + letter grade |
| 1.4.3 Contrast | All badge pairings ≥ 4.5:1 (verified in §2.1, §3.1) |
| 1.4.11 Non-text Contrast | Node borders and edge strokes ≥ 3:1 against canvas background |
| 2.1.1 Keyboard | All graph controls keyboard-accessible. Escape closes panels. Arrow keys navigate tree. |
| 2.4.1 Skip Navigation | Graph canvas has skip link to detail panel / toolbar |
| 2.4.2 Page Title | "Network Topology \| Lakelink Fiber" |
| 2.4.7 Focus Visible | 2px solid `--lf-dark-teal` focus ring on all interactive elements |
| 2.5.8 Target Size | All toolbar buttons and toggle switches ≥ 44×44px touch target |
| 4.1.2 Name, Role, Value | Toggles use `role="switch"`, nodes are focusable with `aria-label` |

**Parallel table view:** The mobile list/tree view (§6.2) serves as the accessible alternative to the visual graph, satisfying WCAG 1.1.1 for complex visualizations.

---

### 12. Brand Compliance Checklist

- [x] Company name: "Lakelink Fiber" throughout (never "Lumen")
- [x] Primary color: `--lf-dark-teal` (#006272) for graph chrome, toolbar, headers
- [x] Body text: `--lf-iron` (#4D4D4D) in all panels and labels
- [x] Accent: `--lf-accent-orange` (#F26522) only for large text, icons, selected-node highlight
- [x] Background: `--lf-platinum` (#E8E8E8) for canvas background
- [x] Risk palette: Reuses BRAND-GUIDE §2.3 severity scale
- [x] Diversity palette: Extends BRAND-GUIDE §2.5 path diversity ratings
- [x] Typography: Inter for all labels, JetBrains Mono for IDs/codes
- [x] Icons: Lucide React, 1.5px stroke
- [x] Elevation: `--shadow-card` for panels, `--shadow-dropdown` for menus
- [x] Spacing: 4px base unit scale
- [x] Border radius: `--radius-md` (8px) on panels and cards

---

### 13. Implementation Phases

| Phase | Deliverable | Dependencies | Priority |
| --- | --- | --- | --- |
| 13a | `/topology` route + toolbar + legend + region-level aggregation | None (uses existing gold tables) | HIGH |
| 13b | Drill-in to site-level nodes + conduit edges | 13a | HIGH |
| 13c | Service path trace (highlight working + protect) | 13b + API endpoint | MEDIUM |
| 13d | SRLG overlay with highlight mode | 13b + API endpoint | MEDIUM |
| 13e | Hazard overlay integration (reuse HAZARD-VIS-SPEC zones) | 13b + HAZARD-VIS-SPEC | MEDIUM |
| 13f | Mobile tree view fallback | 13a | MEDIUM |
| 13g | WebGL renderer for >5K node views | 13b | LOW |

---

### 14. Review Criteria

@designer will evaluate the implementation against:

1. **Layout fidelity:** Hierarchical structure, no random node positions
2. **Color accuracy:** All tokens match BRAND-GUIDE hex values
3. **Contrast compliance:** All text and non-text elements meet stated ratios
4. **Keyboard accessibility:** Full graph navigation without mouse
5. **Responsive transitions:** Clean breakpoint behavior, no layout shift
6. **Mobile fallback:** Tree view renders correctly, all data accessible
7. **Performance:** Initial render <2s on desktop, <3s on tablet
8. **Brand compliance:** Zero "Lumen" references, correct Lakelink Fiber branding

---

*End of specification. Questions or deviation requests → @designer via Lakebase.*

---
