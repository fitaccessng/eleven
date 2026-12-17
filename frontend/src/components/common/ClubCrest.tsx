import type { CSSProperties } from 'react'

export type ClubCrestStyle = 'shield-green' | 'round-blue' | 'classic-red' | 'gold-star'

const crestPalettes: Record<ClubCrestStyle, { main: string; dark: string; light: string; accent: string }> = {
  'shield-green': { main: '#21C76A', dark: '#063B25', light: '#D8FFE7', accent: '#F4C542' },
  'round-blue': { main: '#3478C8', dark: '#102F5A', light: '#E1F0FF', accent: '#F4C542' },
  'classic-red': { main: '#C84A4A', dark: '#681E2A', light: '#FFF0D5', accent: '#E4BD69' },
  'gold-star': { main: '#D2A53C', dark: '#49351A', light: '#FFF1B8', accent: '#F8F3DE' },
}

interface ClubCrestProps {
  style: string
  image?: string | null
  className?: string
}

export function ClubCrest({ style, image, className = 'h-16 w-16' }: ClubCrestProps) {
  if (image) {
    return <img src={image} alt="Club crest" className={`${className} object-contain drop-shadow-lg`} />
  }

  const design: ClubCrestStyle = style in crestPalettes ? style as ClubCrestStyle : 'shield-green'
  const colours = crestPalettes[design]
  const shell: CSSProperties = { filter: 'drop-shadow(0 5px 8px rgb(0 0 0 / 35%))' }

  return (
    <svg
      viewBox="0 0 80 96"
      role="img"
      aria-label={`${design.replace('-', ' ')} club crest`}
      className={`${className} shrink-0`}
      style={shell}
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      {design === 'shield-green' && (
        <>
          <path d="M8 9H72V50C72 68 59 82 40 90C21 82 8 68 8 50V9Z" fill={colours.dark} stroke={colours.light} strokeWidth="2.5" />
          <path d="M14 15H66V49C66 64 55 76 40 83C25 76 14 64 14 49V15Z" fill={colours.main} />
          <path d="M14 15H66V31H14Z" fill={colours.dark} />
          <path d="M14 48L40 29L66 48V57L40 39L14 57V48Z" fill={colours.light} />
          <path d="M40 43L43.4 50L51.1 51.1L45.5 56.5L46.8 64.2L40 60.5L33.2 64.2L34.5 56.5L28.9 51.1L36.6 50L40 43Z" fill={colours.accent} />
          <path d="M23 20H57" stroke={colours.light} strokeWidth="2" strokeLinecap="round" opacity=".8" />
        </>
      )}
      {design === 'round-blue' && (
        <>
          <circle cx="40" cy="44" r="36" fill={colours.dark} stroke={colours.light} strokeWidth="2.5" />
          <circle cx="40" cy="44" r="29" fill={colours.main} stroke={colours.accent} strokeWidth="2" />
          <circle cx="40" cy="44" r="20" fill={colours.dark} stroke={colours.light} strokeWidth="1.5" />
          <path d="M40 27L44.7 36.5L55.2 38L47.6 45.4L49.4 55.8L40 50.9L30.6 55.8L32.4 45.4L24.8 38L35.3 36.5L40 27Z" fill={colours.accent} />
          <circle cx="40" cy="44" r="5" fill={colours.light} />
          <path d="M14 44H21M59 44H66M40 18V25M40 63V70" stroke={colours.light} strokeWidth="2" strokeLinecap="round" />
          <circle cx="40" cy="9" r="2" fill={colours.accent} />
        </>
      )}
      {design === 'classic-red' && (
        <>
          <path d="M10 10H70V51C70 69 57 82 40 90C23 82 10 69 10 51V10Z" fill={colours.light} stroke={colours.accent} strokeWidth="3" />
          <path d="M16 16H64V49C64 63 54 74 40 81C26 74 16 63 16 49V16Z" fill={colours.main} />
          <path d="M24 16H32V66L24 61V16ZM40 16H48V72L40 76V16ZM56 16H64V61L56 66V16Z" fill={colours.light} opacity=".95" />
          <path d="M11 24H69V32H11Z" fill={colours.dark} />
          <path d="M40 35L51 46L40 57L29 46L40 35Z" fill={colours.accent} stroke={colours.dark} strokeWidth="2" />
          <circle cx="40" cy="46" r="5" fill={colours.light} />
        </>
      )}
      {design === 'gold-star' && (
        <>
          <path d="M40 5L47 12L57 9L61 19L72 22L69 33L76 41L69 49L72 60L61 63L57 73L47 70L40 78L33 70L23 73L19 63L8 60L11 49L4 41L11 33L8 22L19 19L23 9L33 12L40 5Z" fill={colours.dark} stroke={colours.accent} strokeWidth="2" />
          <path d="M40 14L46 21L56 19L59 29L68 33L65 43L68 52L58 56L55 66L45 63L40 70L34 63L24 66L21 56L12 52L15 42L12 33L22 29L25 19L35 21L40 14Z" fill={colours.main} />
          <path d="M40 24L44.7 34.2L56 35.5L47.6 43.1L49.8 54.2L40 48.5L30.2 54.2L32.4 43.1L24 35.5L35.3 34.2L40 24Z" fill={colours.light} />
          <path d="M20 74L16 87L29 82L40 91L51 82L64 87L60 74" fill={colours.dark} stroke={colours.accent} strokeWidth="2" strokeLinejoin="round" />
          <path d="M23 79L29 81M57 79L51 81" stroke={colours.light} strokeWidth="2" strokeLinecap="round" />
        </>
      )}
    </svg>
  )
}
