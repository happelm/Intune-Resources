# 📋 Intune Workshop Link Collection


Welcome to the **Intune Workshop Link Collection** repository!  
Here you'll find a **structured collection** of essential resources for Microsoft Intune, Windows management, Entra-ID and related technologies.

---

## 📚 Link Collections

| Workshop | Focus |
|---|---|
| [Intune Basics](Intune1Links.md) | Fundamentals: identity, enrollment, Autopilot, apps, configuration |
| [Intune Advanced](Intune2Links.md) | Advanced scenarios: EPM, LAPS, certificates, remediations, macOS, Linux, Graph |
| [Intune Troubleshooting](Intune3Links.md) | Diagnostics, log files, policy and app deployment troubleshooting |
| [SCMI – ConfigMgr to Intune Migration](SCMILinks.md) | Co-management, tenant attach, cloud-first clients, workload authority, policy and app migration, updates, clean sweep |
| [Windows Autopilot](AutopilotLinks.md) | Registration, profiles and ESP, device preparation and association, pre-provisioning, existing devices, community tools, lifecycle, troubleshooting |

## 📖 Contents

-  Official Microsoft documentation
-  Tutorials, guides, and best practices
-  Community tools and blog posts
-  Resources for Autopilot, App Deployment, Entra ID Connect, and more

All links are categorized and regularly verified.

---

## 🛠️ Automatic Link Checking

This repository uses **GitHub Actions** to perform daily automatic link checks.  
If a link becomes invalid, an issue is automatically created.

Links that redirect **permanently** (HTTP 301/308 on every hop) are replaced with their final URL and committed automatically; the link text stays unchanged.
Not replaced automatically:

- Temporary redirects (302/303/307), intentional short links (`aka.ms`, `go.microsoft.com/fwlink`, ...), locale or query-only changes, and PowerShell Gallery version pins: skipped, listed in the job summary.
- Redirects to another domain, to a sign-in page, or from a Learn article to a hub page or `previous-versions`: reported in the **Redirect Review** issue for a manual decision.

To accept a redirect as is, add a regex for the old URL to [`.redirectignore`](.redirectignore).

---

## 🔧 Usage

- Access linked resources directly.
- New links? ➔ Submit a Pull Request or update the file directly.

---

## 🤝 Contributions

Contributions are welcome!  
Feel free to add new useful links or update existing ones via a **Pull Request**.

---

## 📜 License

This repository is licensed under the **MIT License**.  
Feel free to use, adapt, and share!

---
