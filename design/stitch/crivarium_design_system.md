---
name: "Crivarium"
description: "Editorial, calm, academic-modern design system for Crivarium — rational screening and structured knowledge base of Spiritist Doctrine."
---

# Crivarium — Design System

## Overview

Crivarium is an editorial, calm, academic-modern web application designed for rational inquiry and structured verification against the Spiritist Doctrine codification. Inspired by contemporary research tools (Linear, Perplexity) and digital encyclopedias, the interface prioritizes typographic clarity, generous breathing room, and intellectual rigor. Mystical, esoteric, or neon aesthetics are strictly avoided in favor of warm alabaster paper grounds, crisp white surfaces, deep slate ink, serene indigo-blue primary actions, and a matte gold accent evoking the touchstone ("pedra de toque").

## Colors

The palette is strictly Light Mode, anchored by soft alabaster paper (`#FAF9F6`), pure white reading cards (`#FFFFFF`), and warm hairline borders (`#E5E2DC`). Deep slate (`#18222F`) provides high-contrast legibility for primary text, paired with warm gray (`#5B6573`) for metadata and secondary annotations. Serene indigo-blue (`#264673`) leads primary actions, while matte gold (`#B37D2C`) marks active literal citations and touchstone highlights.

Semantic verdict colors are restrained, legible, and reserved exclusively for coherence verdicts:
- **Compatível**: Emerald green tint (`#ECFDF5`) with deep emerald ink (`#065F46`).
- **Incompatível direto**: Soft terracotta/red tint (`#FEF2F2`) with deep terracotta ink (`#991B1B`).
- **Tensão / Ressalvas**: Warm amber tint (`#FFFBEB`) with deep amber ink (`#92400E`).
- **Não abordado**: Slate-blue tint (`#F1F5F9`) with slate ink (`#334155`).
- **Fora do escopo**: Neutral gray tint (`#F4F4F5`) with charcoal ink (`#3F3F46`).

```yaml
colors:
  primary: "#264673"
  on-primary: "#FFFFFF"
  primary-soft: "#ECF1FF"
  on-primary-soft: "#0A305C"
  gold-touchstone: "#B37D2C"
  gold-soft: "#FBF4E8"
  on-gold-soft: "#633F00"
  background: "#FAF9F6"
  on-background: "#18222F"
  surface: "#FFFFFF"
  on-surface: "#18222F"
  surface-subtle: "#F4F2ED"
  on-surface-subtle: "#5B6573"
  ink-secondary: "#5B6573"
  border-subtle: "#E5E2DC"
  border-strong: "#D0CCC4"
  verdict-compatible-bg: "#ECFDF5"
  on-verdict-compatible-bg: "#065F46"
  verdict-compatible-border: "#A7F3D0"
  verdict-incompatible-bg: "#FEF2F2"
  on-verdict-incompatible-bg: "#991B1B"
  verdict-incompatible-border: "#FECACA"
  verdict-tension-bg: "#FFFBEB"
  on-verdict-tension-bg: "#92400E"
  verdict-tension-border: "#FDE68A"
  verdict-unaddressed-bg: "#F1F5F9"
  on-verdict-unaddressed-bg: "#334155"
  verdict-unaddressed-border: "#CBD5E1"
  verdict-scope-bg: "#F4F4F5"
  on-verdict-scope-bg: "#3F3F46"
  verdict-scope-border: "#E4E4E7"
  theorem-bg: "#F2F4EC"
  on-theorem-bg: "#3B4A26"
  theorem-border: "#C9D3B8"
```

## Typography

Crivarium uses a three-voice typographic system hosted on Google Fonts:
- **Newsreader** (`headline` / `serif`): Editorial serif for main titles, verdict headings, and literal quotations from the codification books.
- **Inter** (`body`): Clean, neutral sans-serif for navigation, logical analysis, atomic claims, and interface controls.
- **JetBrains Mono** (`mono`): Crisp monospace for canonical reference codes (e.g., `LE-q0176-2`, `PR-PLURALIDADE-MUNDOS`).

```yaml
typography:
  display-md:
    fontFamily: "Newsreader"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 38px
    letterSpacing: -0.4px
  headline-lg:
    fontFamily: "Newsreader"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 30px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Newsreader"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: -0.15px
  headline-sm:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: -0.1px
  quote-lg:
    fontFamily: "Newsreader"
    fontSize: 17px
    fontWeight: 400
    lineHeight: 28px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 19px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.3px
  mono-md:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 14px
    letterSpacing: 0px
```

## Layout & Spacing

The desktop layout uses a centered editorial container (max-width `1320px`) with generous horizontal margins (`32px`) and an asymmetric 12-column grid splitting the workspace into a 65% left analysis column and a 35% right literal source inspection panel, separated by a `24px` gutter. Spacing follows a strict `4px` / `8px` grid.

```yaml
spacing:
  xs: 4px
  sm: 8px
  md: 12px
  lg: 16px
  xl: 24px
  2xl: 32px
  3xl: 48px
```

## Elevation & Depth

Crivarium relies on **tonal layering and hairline borders** (`1px solid #E5E2DC`) rather than heavy drop shadows. The alabaster ground (`#FAF9F6`) recedes behind crisp white cards (`#FFFFFF`). Subtle ambient shadows (`0 1px 2px rgba(24, 34, 47, 0.04)`) may be used sparingly on primary interactive cards or elevated panels. No glassmorphism, no backdrop blur, and no glowing effects.

## Shapes

Corner radii are disciplined and architectural, avoiding overly bubbly pills on large containers while keeping interactive badges and tags crisp.

```yaml
rounded:
  xs: 4px
  sm: 6px
  DEFAULT: 8px
  md: 10px
  lg: 12px
  full: 9999px
```

## Motion & Micro-interaction

Transitions are crisp, quiet, and functional. Interactive hover states and accordion expansions settle quickly without bounce or decorative loops.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  panel-expand:
    duration: 180ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone**: Rigorous, calm, neutral, and scholarly. Always in clear, natural Portuguese (pt-BR).
- **Precision**: Distinguish clearly between *Codificação* (Nível 1 · Allan Kardec) and *Obras complementares* (Nível 2).
- **Context Rule**: Never present a spirit response without its original question and subquestion context.
- **Canonical Identifiers**: Always display canonical codes in `JetBrains Mono` (`LE-q0176-2`, `PR-PLURALIDADE-MUNDOS`) as interactive reference chips.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
