Design a clean, minimal security tool web app called "VibeCheck" with the following screens:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


Brand & Style
- **Primary palette — 3 colors:**
  - #FFFFFF — background, surfaces
  - #E8163A — primary accent (bold red: CTAs, severity indicators, logo mark)
  - #0D0D0D — text, headings, borders
- **Supporting colors (used sparingly):**
  - #FFF0F2 — very light red tint, used for card hover states and subtle backgrounds
  - #F5F5F5 — off-white for input fields, secondary surfaces
- **Dark theme toggle** (top right of every screen): switches to #0D0D0D background, #1A1A1A surfaces, white text — accent red stays the same 
across both modes
- Font: Inter throughout. Monospace: JetBrains Mono for code only
- Rounded corners: 10px cards, 6px buttons, 4px badges
- Clean, editorial feel — think Stripe or Linear, not a hacker tool

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


Screen 1 — Landing / Input Page (Light mode)
- Full white background
- Top navbar: "VibeCheck" wordmark left (bold black, with a small red shield icon before it), dark theme toggle button far right (moon icon)
- Hero section centered, generous whitespace:
  - Small red label above headline: SECURITY AUDIT  in red, uppercase, letter-spaced
  - Large black headline: "Your app is live. Is it safe?"
  - Subheadline in medium gray: "Paste your GitHub URL or drop your project ZIP. Get a plain-English security report in under 2 minutes. No 
login. No setup."
- Input card below hero — white card with a #0D0D0D 1px border, light shadow:
  - Two tabs at top: "GitHub URL" and "Upload ZIP" — active tab underlined in red
  - GitHub URL tab: clean text input, placeholder https://github.com/you/your-app, red "Scan Now" button to the right (white text on red, bold
)
  - Upload ZIP tab: drag-and-drop zone, dashed #0D0D0D border, upload icon, text "Drop your ZIP here or click to browse", red "Scan Now" 
button below
- Three trust badges below the card in a row, small gray text with a checkmark icon: "No login required" · "Files deleted after scan" · 
"Static analysis only"
- Clean white footer, minimal

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


Screen 1B — Same page in Dark mode
- Background #0D0D0D, surfaces #1A1A1A
- Text white, borders #2A2A2A
- Red accent stays #E8163A — same buttons, same tabs
- Trust badges in muted gray
- Show this as a side-by-side or second artboard next to Screen 1

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


Screen 2 — Scanning / Progress Page
- White background (light mode)
- Centered card, clean border, generous padding
- Repo name or filename at top in JetBrains Mono, small, gray
- Vertical stepper with 5 steps:
  1. Mapping your codebase
  2. Running static analysis
  3. Tracing data flows
  4. Checking vulnerability chains
  5. Writing your report
- Completed steps: black text + small red checkmark
- Active step: red text + red pulsing dot indicator to the left
- Pending steps: light gray text
- Below stepper: single line of monospace gray text > Analyzing routes/users.py...
- Bottom: small gray text "Usually under 90 seconds"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


Screen 3 — Results Dashboard (Light mode)
- White background, clean top navbar: VibeCheck logo left, scanned repo name center in monospace, "Download PDF" outlined red button right
- Summary bar below navbar — white card with subtle bottom border:
  - Four numbers in a row with colored labels:
    - 3 Critical — red #E8163A
    - 4 High — deep orange #D95000 (one extra color, only here)
    - 7 Medium — amber #B87800 (one extra color, only here)
    - 2 Low — gray #6B6B6B
  - Thin colored underline under each number matching its color
- Finding cards below — white cards, 1px border, 10px radius, stacked vertically:
  - Left edge: 4px vertical colored bar matching severity (red / orange / amber / gray)
  - Top row: bold black vulnerability title left, severity badge right (e.g. CRITICAL in red text on #FFF0F2 background)
  - Body: 2 lines of gray explanation text
  - Expandable section (chevron toggle):
    - Two code blocks side by side
    - Left block: labeled "Vulnerable" — light red tint background #FFF0F2, red top border, JetBrains Mono, realistic Python Flask SQLi 
snippet
    - Right block: labeled "Fixed" — light green tint #F0FFF4, green top border, corrected code
    - "Copy Fix" small outlined button bottom right
- First card shown expanded by default
- Use realistic content: title "Any visitor can read every user's email address", file app/routes/users.py line 47, real-looking code

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


Screen 4 — Mobile Results (375px, light mode)
- Same white background
- Finding cards full width
- Code blocks stacked vertically: Vulnerable on top, Fixed below
- "Download PDF" full-width red button pinned to bottom

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


All screens pixel-perfect and production-ready, not wireframes. Realistic placeholder content throughout. Show light and dark mode for the 
landing page. Consistent 8px spacing grid.