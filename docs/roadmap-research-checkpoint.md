# Roadmap research checkpoint

December 11, 2026. This assessment uses public documentation. Hands-on screen
reader testing is currently available only with VoiceOver on macOS. Windows
products and automation options described here have not been tested by CBPUT.

## Technology adoption evidence

WebAIM Screen Reader User Survey #11 received 1,780 valid responses in
July–August 2026. Of the 1,773 answers to the primary desktop/laptop
screen reader question, 975 selected JAWS (55.0%), 584 selected NVDA
(32.9%), and 116 selected VoiceOver (6.5%). The combined ZoomText/Fusion
category received 37 selections (2.1%). That category cannot establish
Fusion usage separately. WebAIM describes its sample as uncontrolled.
The figures describe respondents, with uneven regional representation,
and cannot estimate worldwide market share. [WebAIM survey results](https://webaim.org/projects/screenreadersurvey11/)

The 2026 Stack Overflow Developer Survey reports extensive development
work during the previous year. Among 14,099 respondents to the languages
question, 62.0% selected JavaScript, 58.2% selected HTML/CSS, and 43.8%
selected TypeScript. Among 10,281 respondents to the web technologies
question, 41.5% selected React, 20.6% selected Next.js, and 16.0%
selected Angular. These are multiple-selection questions with different
denominators. HTML and CSS are grouped, and the figures do not measure
ARIA usage or production deployments. The overall survey includes 30,903
responses from 169 countries. Treat these figures as prioritization
evidence from survey respondents. [Technology results](https://survey.stackoverflow.co/2026/technology/data)
[Survey methodology](https://survey.stackoverflow.co/2026/methodology)

## Assistive technology automation

**Guidepup and early VoiceOver automation.** The MIT-licensed Guidepup
library documents support for real VoiceOver, NVDA, and Orca. Its VoiceOver
API includes navigation commands and a spoken phrase log. A small optional
pilot could compare spoken names and roles, sequential navigation, and
activation on synthetic fixtures with manually collected VoiceOver
observations. It would require a supervised desktop session, a pinned tool
and asset inventory, and explicit approval for the necessary macOS
Accessibility and VoiceOver AppleScript permissions. The pilot should use
normal user-granted permissions with System Integrity Protection intact
and without editing macOS privacy databases. Record browser results,
speech-log observations, and manual pointer recognition separately.
[Guidepup license metadata](https://github.com/guidepup/guidepup/blob/main/package.json)
[Supported screen readers](https://www.guidepup.dev/docs/api/class-guidepup)
[VoiceOver API](https://www.guidepup.dev/docs/api/class-voiceover)
[Manual VoiceOver setup](https://www.guidepup.dev/docs/guides/manual-voiceover-setup)

**JAWS interfaces.** Freedom Scientific publishes its JAWS scripting
reference and a Windows UI Automation interface for use from scripts.
The vendor documents ARM64 FSAPI support in JAWS 2026 for applications
that call JAWS script functions. Evaluate documented scripting or FSAPI
entry points in an authorized interactive Windows session. A test must
establish whether those interfaces can drive browser navigation and
capture the actual speech and focus evidence needed by CBPUT.
[JAWS scripting reference](https://support.freedomscientific.com/support/jawsdocumentation/FSDN)
[JAWS UIA Script API](https://support.freedomscientific.com/support/jawsdocumentation/UIAScriptAPI)
[JAWS 2026 release notes](https://support.freedomscientific.com/Downloads/JAWS/JAWSWhatsNew?version=2026)

**JAWS Inspect.** Vispero documents speech and braille capture and
exportable reports. The unlicensed product shows partial text, and a
license unlocks full output. Human-reviewed report import is a viable
research path. Confirm a supported CLI or API, unattended use rights,
and compatibility of the exact release on Windows ARM64 before planning
automated integration. JAWS Inspect reports supplement manual JAWS
navigation and activation checks. [Vispero JAWS Inspect](https://vispero.com/jaws-inspect-accessibility-testing-tool/)

**Demonstration-mode licensing.** Freedom Scientific documents a
reboot-limited 40-minute mode for JAWS, ZoomText, and Fusion. The
published JAWS EULA describes limited demonstrations and restricts
commercial use of this mode. Repeated or unattended engineering
validation needs an appropriate testing entitlement and confirmation
covering the proposed VM or CI use. Treat JAWS Inspect licensing
separately. Check the EULA and account requirements for the exact
release and jurisdiction. The JAWS 2026 release documentation identifies
a Vispero account requirement in the United States.
[Activation guide](https://www.freedomscientific.com/training/enterprise/activating-software-licenses/)
[JAWS EULA](https://support.freedomscientific.com/products/EULAS/JAWSEula/1000)
[JAWS 2026 release notes](https://support.freedomscientific.com/Downloads/JAWS/JAWSWhatsNew?version=2026)

**Windows ARM64 virtualization.** Microsoft lists specific authorized
Parallels Desktop versions for Windows 11 Pro and Enterprise Arm guests
on specific Apple Silicon generations. Check the host, hypervisor,
guest build, and Windows license together. Freedom Scientific documents
Windows 11 ARM64 support for JAWS and Fusion, and NV Access documents
Windows 11 ARM64 support. These statements establish a candidate
environment. Test the exact guest combinations for screen reader
speech, browser integration, keyboard routing, focus, and relevant
braille or capture tools. Verify JAWS Inspect architecture and licensing
separately. A native or remote Windows test host is an alternative if
VM support or licensing cannot be established.
[Microsoft virtualization guidance](https://support.microsoft.com/en-gb/windows/experience/platform-variants/options-for-using-windows-11-with-mac-computers-with-apple-m1-m2-and-m3-chips)
[Freedom Scientific ARM64 support](https://support.freedomscientific.com/downloads/arm64)
[NV Access user guide](https://download.nvaccess.org/documentation/en/userGuide.html)

## Path to generated frozen-app dialog corrections

The hand-authored prototype verified three corrected actions in
Chromium. Their button crops and pointer hits matched the originals at
the tested viewport, and the corrected keyboard actions forwarded
one intended event and restored focus. The detector and review-only
generator still abstain on the frozen application. A nested renderer
uses a message and discriminating state read from a mutable session,
constructs a forwarding selector indirectly, and is called from
separate callbacks. A controlled runtime observation only corroborates
the executed path. The generator also lacks a joint markup, proxy
lifecycle, CSS and focus transformation.

The smallest reusable path is a bounded proof for one rendering state:

1. Trace a literal state assignment to the matching read within a
   single callback and one resolved renderer chain. Require the
   write and read to use the same stable receiver and key, and refuse
   paths with competing writes, aliasing, or intervening calls that
   could mutate state. Resolve only demonstrably finite local or
   imported constants. Track the message argument independently
   and preserve its original expression and evaluation.
2. Map that proven state to a unique conditional template branch and
   forwarding target. Corroborate the rendered control and callback
   outcome with source-fingerprint-bound evidence from a fresh
   contained run. Require coverage of every instance affected by
   the proposed edit. Keep unresolved instances on the original path.
3. Generate a review-only proposal using the existing source trace,
   observation, and fingerprinted edit structures. Start with a
   synthetic fixture and one eligible action. A complete proposal
   needs native button markup, a verified way to remove the internal
   proxy from the accessibility tree and Tab order, and a scoped
   focus and style change. The existing single-markup generator can
   preview the markup portion. Multi-file composition and verification
   need design review before implementation.

A separately reviewed, maintainer-authored parameterization could expose
explicit action semantics at call sites and make subsequent generated
edits easier to verify. Continuing to report and abstain preserves the
current safety boundary when source coverage is insufficient. Runtime
instrumentation can improve diagnostics for observed cases, but cannot
make unobserved states eligible.

Before considering a generated correction ready, reproduce the source
finding, review the diff and dependency impact, verify unrelated
states independently, and repeat strict regression, frozen benchmark,
and contained runtime checks. Compare names and native roles, keyboard
navigation and activation, focus restoration, single-event forwarding,
fixture outcomes, screenshots, and pointer samples at the center,
edges, corners, padding, and glyph. Record manual VoiceOver
recognition and activation separately. Keep Override Confirm ineligible
until full audio resumption has been functionally verified. The
existing v0.2 release acceptance criteria remain in force.
