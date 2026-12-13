# Web UI source

React + Tailwind + Framer Motion, built into ONE file that Streamlit loads as a custom component.

    npm install
    npm test          # UI tests (vitest)
    npm run build     # writes dist/index.html
    copy dist\index.html ..\ui\serein\dist\index.html

You only need Node if you change the design. The built file is already committed in `ui/serein/dist/`.
Open `ui/serein/dist/index.html` by double-clicking for a preview with fake data (no Streamlit needed).
