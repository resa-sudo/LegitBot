---
name: LegitBot
description: A restrained sports publication with a working photo preparation desk.
colors:
  ink: "#17201c"
  paper: "#f5f6f2"
  green: "#b9ef66"
  muted: "#526057"
  line: "#cbd2c8"
  white: "#fff"
  error: "#852e18"
  desk: "#e6eadf"
  secondary: "#eef1e8"
  focus: "#347314"
  success: "#335819"
  unavailable: "#5f4b24"
  progress: "#6b9f30"
  dark-caption: "#d9e4dc"
typography:
  display:
    fontFamily: "Manrope, Arial, sans-serif"
    fontSize: "clamp(3.2rem, 7.3vw, 6rem)"
    fontWeight: 800
    lineHeight: 1.05
    letterSpacing: "-0.04em"
  headline:
    fontFamily: "Manrope, Arial, sans-serif"
    fontSize: "clamp(1.8rem, 3.2vw, 2.7rem)"
    fontWeight: 750
    lineHeight: 1.18
    letterSpacing: "-0.035em"
  title:
    fontSize: "1.15rem"
    fontWeight: 750
    lineHeight: 1.4
  step-title:
    fontSize: "1.65rem"
    fontWeight: 750
    lineHeight: 1.4
    letterSpacing: "-0.025em"
  body:
    fontFamily: "Manrope, Arial, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.65
  supporting:
    fontSize: "0.94rem"
  label:
    fontSize: "0.875rem"
  button:
    fontFamily: "Manrope, Arial, sans-serif"
    fontSize: "1rem"
    fontWeight: 700
    lineHeight: 1.65
rounded:
  control: "6px"
  conversation: "14px"
spacing:
  action-gap: "10px"
  compact: "16px"
  mobile-gutter: "20px"
  tablet-gutter: "24px"
  conversation-inset: "28px"
  group: "32px"
  desktop-gutter: "48px"
  section-compact: "64px"
  section: "96px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.white}"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "14px 22px"
  button-secondary:
    backgroundColor: "{colors.secondary}"
    textColor: "{colors.ink}"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "14px 22px"
  button-text:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    padding: "12px 0"
  conversation:
    backgroundColor: "{colors.white}"
    rounded: "{rounded.conversation}"
  conversation-header:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.white}"
    padding: "18px 26px"
  conversation-body:
    padding: "28px"
---

# Design System: LegitBot

## Overview

**Creative North Star: "Contemporary sports publication"**

Large editorial type, paper-like surfaces and a single lime highlight make the product recognisable without implying expert authority. The interface feels direct and readable: the instructions and the working sequence carry the story. Product limits receive the same typographic care as the promise.

The photo desk is the one elevated surface. Surrounding content uses open columns and ruled rows so evidence stays easy to scan. This document records the implemented website, not a proposed Telegram theme. Source of visual truth: `site/styles.css`, `site/index.html` and `site/app.js`; the surface composition contract remains in `.impeccable/surface-brief.md`.

**Key Characteristics:**
- Strong Manrope headings with restrained tracking.
- Paper, dark ink and a deliberate lime highlight.
- Open editorial layout around one functional photo desk.
- Explicit progress, recoverable errors and visible unavailable zones.

## Colors

### Primary

Green is a highlighter: it marks the hero's operative word and the product boundary headline. Primary action controls use ink and white, so the highlight does not compete with the action hierarchy. Focus and progress use darker greens with distinct functional roles.

### Neutral

Paper is the page ground; the desk surface separates the interactive section; white holds its conversation. Ink carries headings and primary controls. Muted text is a green-tinted supporting voice, and line separates editorial rows. Dark-caption is reserved for supporting text on ink.

Error communicates an unsuccessful simulated attempt; success communicates the safe fixed-insole instruction. Unavailable describes a legitimate missing zone, not an error. Meaning must also remain explicit in text.

**The Evidence Rule.** A completed zone is a workflow state, never a visual authenticity certificate.

## Typography

Manrope is self-hosted as `site/assets/manrope.ttf` with `font-display: swap` and variable weights 200–800. `site/assets/OFL-Manrope.txt` carries the SIL Open Font License 1.1. Arial and the generic sans family are loading fallbacks, not the intended display voice. No icon font or decorative monospace is used.

The display, headline and body roles are normative in the frontmatter. Step titles sit between headings and body; supporting copy and labels are intentionally smaller. Headings use balanced wrapping. The hero changes to a fixed 3.3rem at the narrow breakpoint, rather than continuing the desktop clamp. Navigation uses 0.94rem/600, reducing to 0.8rem on narrow screens. The wordmark uses 1.75rem/800 with −0.04em tracking, reducing to 1.5rem.

Instructions preserve authored line breaks. The demo disclosure has a 74ch cap; other prose is constrained by its column, not by a universal character-width rule. Progress and checklist numbers use tabular numerals. Links use a visible underline offset, and the navigation alone omits resting underlines.

## Layout

The centered container is at most 1220px wide, including its side padding. Desktop padding is 48px; at 800px and below it becomes 24px, and at 420px and below it becomes 20px. Full-width desk and boundary backgrounds contain this same padded wrapper.

Desktop photo desk: checklist and conversation use 1fr / 1.65fr columns with a 36px gap. At 800px the conversation comes first in one column, followed by a two-column checklist; at 420px the checklist becomes one column. The conversation has 28px body padding, reduced to 22px at 420px. Its desktop minimum body height is 400px, removed at 800px.

Editorial and boundary regions use 1fr / 1.2fr columns with an 80px gap, collapsing to one column and 28px gap at 800px. Case rows use 1fr / 1.55fr / 0.55fr, then one column. Architecture uses four columns, then two at 800px. The header height changes from 104px to 82px. Large content sections use 96px vertical padding, reduced to 64px at 800px.

## Elevation & Depth

Most surfaces are flat, separated by tone or a thin rule. Only the conversation carries a soft offset shadow (`0 12px 35px #17201c0d`). It has no outer border. Editorial rows and the conversation footer use a single divider, not a stack of nested cards.

The implementation has no entrance animation, loading animation or general transition system. Native smooth anchor scrolling is the only motion; reduced-motion preference changes it to immediate scrolling. Do not document proposed motion as already shipped.

## Shapes

The conversation is gently rounded; buttons have tighter corners. The highlight is rectangular, progress is a flat five-pixel strip, and the content rows remain unboxed. The wordmark is text. The three-pixel top rule in architecture connects each short pipeline stage; it is not an alert treatment.

## Components

### Actions and navigation

Primary and secondary controls share padding, weight and a 48px minimum height. Text actions use underlines and a 44px minimum height. Hover applies `brightness(.94)` to enabled buttons; link hover thickens its underline. Keyboard focus uses a three-pixel green outline with a five-pixel offset. Disabled buttons have 45% opacity and a blocked cursor. There is no authored pressed-state transition.

Navigation remains inline at both breakpoints; its spacing reduces from 32px to 16px on narrow screens. A skip link becomes visible on focus. Text selection uses the green highlight and ink. Scrollbars retain browser defaults; there are no editable fields and no custom caret styling.

### Photo desk

The dark header, progress labels, instruction, purpose and action stack form one conversational unit. A successful conditional choice changes the checklist and keeps the remaining required step visible. Error copy states the problem and how to retry. Reset restores the empty first step; review shows received, unavailable and missing counts. The website simulates outcomes and has no upload, asynchronous loading or network-pending state.

The checklist's active zone is bold and marked with `aria-current="step"`; received and unavailable states are spelled out. Progress uses native semantic `progress`. Step content has `aria-live="polite"` and `aria-atomic="true"`; feedback has its own polite status announcement. Review/reset/retake move focus to the relevant content. The demo's retake control specifically reshoots the top view; the Telegram flow supports choosing any applicable zone. These semantics are implemented; an actual screen-reader session has not been claimed.

### Editorial rows

Feature definitions and product decisions use rules, aligned text and generous vertical separation. Labels explain the content; they are not badges or promotional metrics. Supporting links lead to the evidence documents.

## Do's and Don'ts

### Do

- Do retain the Manrope family and the paper/ink/highlighter relationship.
- Do use explicit text for received, unavailable and unsuccessful states.
- Do preserve the shared container padding inside full-width backgrounds.
- Do place product limits close to the promise and the result.
- Do check the actual long Russian instructions at both responsive breakpoints.

### Don't

- Don't turn a successful photo step into a real/fake badge or accuracy percentage.
- Don't wrap every paragraph in a rounded card; reserve elevation for the photo desk.
- Don't introduce ornamental icon fonts, photographic hero promises or unauthorised expert marks.
- Don't describe simulated photos, proposed animation or external device testing as implemented evidence.
