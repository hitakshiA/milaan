# Interface parts from other people

The components in this folder were copied from the libraries below and changed for Milaan. They belong to their authors and stay under their authors' licences. The Apache License of Milaan does not cover them.

The copyright line and the full licence text of every library are in [`web/public/licences.txt`](../../public/licences.txt), together with those of the packages and fonts. The product serves that file at `/licences.txt`.

| Our file | Copied from | Licence and copyright |
|---|---|---|
| `affectui/decision-inbox.tsx`, `dropdown-menu.tsx`, `resizable.tsx`, `segmented-control.tsx`, `tooltip.tsx` | [affectUI](https://github.com/flohoeller/affectui), `components/`, same file names | MIT, 2026 Florian Höller (adfects) |
| `motion-primitives/image-comparison.tsx`, `progressive-blur.tsx`, `text-shimmer.tsx` | [Motion Primitives](https://github.com/ibelick/motion-primitives), `components/core/`, same file names | MIT, 2024 ibelick |
| `cult-ui/direction-aware-tabs.tsx`, `texture-button.tsx` | [Cult UI](https://github.com/nolly-studio/cult-ui), `apps/www/registry/default/ui/`, same file names. `texture-button.tsx` was written again and keeps the two layers of the original | MIT, 2023 Jordan-Gilliam |
| `react-bits/count-up.tsx`, `threads.tsx` | [React Bits](https://github.com/DavidHDev/react-bits), `CountUp` and `Threads`, TypeScript with Tailwind | MIT with the Commons Clause, 2026 David Haz |
| `animate-ui/dialog.tsx`, `highlight.tsx` | [Animate UI](https://github.com/imskyleen/animate-ui), `apps/v1/apps/www/registry/primitives/`, `base/dialog/index.tsx` and `effects/highlight/index.tsx` | MIT with the Commons Clause, 2025 Elliot Sutton |

`cn.ts` is the usual small helper around `clsx` and `tailwind-merge`. `hooks.ts` is ours.

## The Commons Clause (React Bits, Animate UI)

These two licences are not open source licences in the usual sense, because they limit what may be done with the code. Both allow using, copying, changing and publishing the components as part of an application, website or product, also a commercial one. React Bits forbids selling, sublicensing or redistributing the components themselves, alone, in a bundle or as a ported version. Animate UI forbids selling or redistributing the components themselves in their original form, alone or in a bundle.

Milaan is a free application and uses four of these files as parts of its screens, which we read as the permitted case. The authors have not confirmed this reading. Whoever builds on Milaan may keep the files as part of an application. Taking them out of this folder to offer them as components, free or paid, is not allowed.

## Packages and fonts

The packages that end up in the built JavaScript and CSS are all under the MIT License: `@base-ui/react`, `@base-ui/utils`, `@floating-ui/utils`, `@phosphor-icons/react`, `border-beam`, `clsx`, `framer-motion`, `motion`, `motion-dom`, `motion-utils`, `react`, `react-dom`, `react-use-measure`, `scheduler`, `tailwind-merge`, `tailwindcss`, `thinking-orbs` and `use-sync-external-store`. The build removes their copyright lines from the code, so `licences.txt` has to go wherever the built files go.

The fonts are under the SIL Open Font License 1.1: Inter and Anek Devanagari in the interface, eight more Anek families and Noto Sans Arabic on the website, and Kalam on the drawn sample pages.
