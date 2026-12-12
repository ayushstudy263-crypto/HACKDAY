# Open-source project research

Research checked on 2026-12-12. Google search pages returned client-rendered HTML without readable result listings in this environment, so candidates were found with targeted GitHub repository searches. Repository details and license identifiers below were verified against the linked upstream GitHub repositories. This is a focused shortlist, not an exhaustive search of the web.

| Project | License | Relevance | Decision |
| --- | --- | --- | --- |
| [Chart.js](https://github.com/chartjs/Chart.js) | MIT | Browser charts for portfolio financials and project indicators. | Suitable for a future richer time-series view. Not imported now: the portal has no historical snapshots, and its existing risk, investment and EVM visualizations work without a runtime dependency. |
| [OpenProject](https://github.com/opf/openproject) | GPL-3.0 | Full project/portfolio-management platform with roadmaps, timelines and work packages. | Useful product/workflow reference; too large to reuse as individual frontend files in this static portal. |
| [Taiga](https://github.com/kaleidos-ventures/taiga) | MPL-2.0 | Full project management platform with agile planning and collaboration. | Useful workflow reference; its full application is not a drop-in static component. |

No third-party source files or binaries were copied into this repository. The existing app is a small, dependency-free static portal; importing a full application or an unused charting library would increase the deployment and license-maintenance burden without enabling a current requirement. If a library is adopted later, place its unmodified distribution and full upstream license in a dedicated `vendor/<project>/` directory and document the version and changes.
