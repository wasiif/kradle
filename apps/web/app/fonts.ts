import {
  Atkinson_Hyperlegible,
  Inter,
  Lateef,
  Literata,
  Merriweather,
  Noto_Nastaliq_Urdu,
  Nunito,
} from 'next/font/google';

export const inter = Inter({ subsets: ['latin'], variable: '--font-inter', display: 'swap' });

export const literata = Literata({ subsets: ['latin'], variable: '--font-literata', display: 'swap', preload: false });
export const merriweather = Merriweather({ subsets: ['latin'], weight: ['400', '700'], variable: '--font-merriweather', display: 'swap', preload: false });
export const atkinsonHyperlegible = Atkinson_Hyperlegible({ subsets: ['latin'], weight: ['400', '700'], variable: '--font-atkinson', display: 'swap', preload: false });
export const nunito = Nunito({ subsets: ['latin'], variable: '--font-nunito', display: 'swap', preload: false });
export const notoNastaliqUrdu = Noto_Nastaliq_Urdu({ subsets: ['arabic'], variable: '--font-nastaliq', display: 'swap', preload: false });
export const lateef = Lateef({ subsets: ['arabic'], weight: '400', variable: '--font-lateef', display: 'swap', preload: false });

export const fontVariables = [
  inter.variable,
  literata.variable,
  merriweather.variable,
  atkinsonHyperlegible.variable,
  nunito.variable,
  notoNastaliqUrdu.variable,
  lateef.variable,
].join(' ');
