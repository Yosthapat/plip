/** Icon paths from design.md. All drawn on a 24 × 24 stroke grid. */
export const ICON_PATHS = {
  logo: 'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15M15 6v15',
  sun: 'M12 7a5 5 0 1 0 0 10a5 5 0 1 0 0-10M12 1v3M12 20v3M1 12h3M20 12h3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1',
  part: 'M8 2v1.5M2.5 7H1M3.8 3.8l1 1M11.8 7.6A4 4 0 1 0 4.6 10M9 20h8a3.5 3.5 0 0 0 .4-7A5 5 0 0 0 8 13a3.5 3.5 0 0 0 1 7z',
  cloud: 'M7 18h10a4 4 0 0 0 .5-8A6 6 0 0 0 6 9.5 4.3 4.3 0 0 0 7 18z',
  rain: 'M7 15h10a4 4 0 0 0 .5-8A6 6 0 0 0 6 6.5 4.3 4.3 0 0 0 7 15zM8 18l-1 3M12 18l-1 3M16 18l-1 3',
  sight: 'M12 2v3M8.5 22L12 5l3.5 17M10 14h4M6 22h12M10.6 10h2.8',
  food: 'M3 11h18a9 9 0 0 1-18 0zM8 22h8M9 3c-1 1.5 1 2.5 0 4.5M13 3c-1 1.5 1 2.5 0 4.5',
  view: 'M2 20l7-12 4 6 3-4 6 10z',
  stay: 'M3 6v14M3 14h18v6M21 14v-2a3 3 0 0 0-3-3h-7v5M7 10.5h.01',
  transport: 'M6 3h12a2 2 0 0 1 2 2v10a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V5a2 2 0 0 1 2-2zM4 11h16M8 21l2-3M16 21l-2-3',
  smile: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M8.5 14a4 4 0 0 0 7 0M9 9.5h.01M15 9.5h.01',
  heart: 'M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z',
  pin: 'M12 17v5M8 3h8l-1 5 3 3v2H6v-2l3-3z',
  bus: 'M5 4h14v12H5zM5 11h14M7 19v2M17 19v2M5 16h14v3H5z',
  external: 'M7 17L17 7M8 7h9v9',
  plus: 'M12 5v14M5 12h14',
  close: 'M6 6l12 12M18 6L6 18',
  calendar: 'M4 5h16v16H4zM4 10h16M8 3v4M16 3v4',
  book: 'M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11',
  share: 'M12 15V3M7 8l5-5 5 5M5 13v7h14v-7',
  download: 'M12 3v12M7 10l5 5 5-5M5 21h14',
  pencil: 'M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4',
} as const

export type IconName = keyof typeof ICON_PATHS
