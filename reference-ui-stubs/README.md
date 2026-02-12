# Reference UI Stubs

A lightweight, modern HTML/CSS/JS stub to visualize approvals, audit events, and workflows for Automation Foundry. This project is intended for storytelling, quick demos, and as a starting point for UI development.

## Features

- **Modern Dashboard Layout**: Responsive grid layout using CSS Flexbox and Grid.
- **Interactive Stubs**: JavaScript-powered mock data for Approvals, Audit Logs, and Workflows.
- **Clean Architecture**: Separated concerns with organized CSS and JS files.
- **No Dependencies**: Pure vanilla HTML5, CSS3, and ES6 JavaScript.

## Directory Structure

```
/
├── README.md           # Project documentation
└── static/
    ├── index.html      # Main dashboard entry point
    ├── css/
    │   └── style.css   # Global styles and layout
    └── js/
        └── script.js   # Mock data rendering and interaction logic
```

## Usage

1.  Clone the repository.
2.  Open `static/index.html` in any modern web browser.
3.  Interact with the dashboard (Approve buttons, navigation links) to demonstrate UI flows.

## Customization

-   **Styles**: Edit `static/css/style.css` to change the color scheme or layout.
-   **Data**: Modify `static/js/script.js` to change the mock data populated in the cards.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=reference-ui-stubs
```

## Usage
See the sections above and open `static/index.html` in a browser.

## Configuration
No mandatory configuration. Optional settings are documented in the package code and examples.

## Version
`0.1.0` (see `VERSION.md`)

## Changelog
See `CHANGELOG.md`.

## License
MIT License. See repo root `LICENSE`.