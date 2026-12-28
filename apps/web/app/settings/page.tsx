import Image from 'next/image';
import ThemeSwitcher from '@/components/theme/ThemeSwitcher';

export default function SettingsPage() {
  return (
    <main className="min-h-screen">
      <nav className="mx-auto flex max-w-5xl items-center justify-between px-6 py-6">
        <a href="/" aria-label="Kradle home">
          <Image src="/brand/kradle-logo.svg" alt="Kradle" width={96} height={62} priority className="h-14 w-auto" />
        </a>
        <a className="text-sm font-semibold text-muted hover:text-ink" href="/dashboard">Back to library</a>
      </nav>

      <div className="mx-auto max-w-5xl px-6 pb-20 pt-10">
        <header className="border-b border-line pb-9">
          <p className="text-xs font-bold uppercase tracking-[0.28em] text-accent-text">Your preferences</p>
          <h1 className="mt-3 font-serif text-4xl tracking-tight text-ink sm:text-5xl">Reading environment</h1>
          <p className="mt-3 max-w-xl leading-7 text-muted">These controls will shape every reading session. Your theme is saved on this device and will sync to your account soon.</p>
        </header>

        <section className="border-b border-line py-9">
          <div className="flex items-end justify-between gap-5">
            <div><h2 className="font-serif text-2xl text-ink">Display theme</h2><p className="mt-2 text-sm text-muted">Choose the light level that fits the room.</p></div>
          </div>
          <ThemeSwitcher />
        </section>

        <section className="grid gap-8 py-9 sm:grid-cols-2">
          <div><h2 className="font-serif text-2xl text-ink">Typeface</h2><p className="mt-2 text-sm leading-6 text-muted">Literata is the default for comfortable long-form reading.</p><div className="mt-5 rounded-xl border border-accent bg-surface px-4 py-3 text-sm font-bold text-ink">Literata <span className="float-right text-xs font-normal text-muted">Selected</span></div></div>
          <div><h2 className="font-serif text-2xl text-ink">Text size</h2><p className="mt-2 text-sm leading-6 text-muted">Adjust the scale without changing the reading width.</p><div className="mt-5 flex items-center gap-3"><button type="button" aria-label="Decrease text size" className="h-10 w-10 rounded-full border border-line text-lg text-ink hover:border-accent">−</button><div className="h-1.5 flex-1 rounded-full bg-line"><div className="h-full w-1/2 rounded-full bg-primary" /></div><button type="button" aria-label="Increase text size" className="h-10 w-10 rounded-full border border-line text-lg text-ink hover:border-accent">+</button></div></div>
        </section>
      </div>
    </main>
  );
}
