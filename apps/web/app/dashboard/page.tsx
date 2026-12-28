import Image from 'next/image';
import ImportPanel from '@/components/dashboard/ImportPanel';
import { THEMES } from '@/lib/theme/tokens';

export default function DashboardPage() {
  return (
    <main className="min-h-screen">
      <nav className="mx-auto flex max-w-7xl items-center justify-between px-6 py-6 lg:px-10">
        <a href="/" aria-label="Kradle home">
          <Image src="/brand/kradle-logo.svg" alt="Kradle" width={96} height={62} priority className="h-14 w-auto" />
        </a>
        <div className="flex items-center gap-4 text-sm font-semibold text-muted">
          <a className="transition-colors hover:text-ink" href="/settings">Settings</a>
          <form action="/auth/signout" method="post">
            <button type="submit" className="transition-colors hover:text-ink">Sign out</button>
          </form>
          <a className="rounded-full border border-line px-4 py-2 transition-colors hover:border-accent hover:text-accent-text" href="/">Exit</a>
        </div>
      </nav>

      <div className="mx-auto max-w-7xl px-6 pb-20 pt-10 lg:px-10">
        <header className="flex flex-col justify-between gap-6 border-b border-line pb-9 sm:flex-row sm:items-end">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.28em] text-accent-text">Your reading space</p>
            <h1 className="mt-3 font-serif text-4xl tracking-tight text-ink sm:text-5xl">Library</h1>
            <p className="mt-3 max-w-xl leading-7 text-muted">Your saved reading sessions will live here, ready when you are.</p>
          </div>
          <a className="inline-flex items-center justify-center rounded-full bg-primary px-5 py-3 text-sm font-bold text-primary-fg transition-colors hover:bg-primary-hover" href="/reader/new">
            Add a reading <span className="ml-2 text-base" aria-hidden="true">+</span>
          </a>
        </header>

        <section className="grid gap-4 py-8 sm:grid-cols-3" aria-label="Reading overview">
          <div className="border-l-2 border-accent px-5 py-1"><p className="text-xs font-bold uppercase tracking-[0.18em] text-muted">In library</p><p className="mt-2 font-serif text-3xl text-ink">0</p></div>
          <div className="border-l-2 border-line px-5 py-1"><p className="text-xs font-bold uppercase tracking-[0.18em] text-muted">In progress</p><p className="mt-2 font-serif text-3xl text-ink">0</p></div>
          <div className="border-l-2 border-line px-5 py-1"><p className="text-xs font-bold uppercase tracking-[0.18em] text-muted">Minutes read</p><p className="mt-2 font-serif text-3xl text-ink">0</p></div>
        </section>

        <section className="grid gap-8 lg:grid-cols-[1fr_0.7fr]">
          <div className="rounded-[1.75rem] border border-line bg-surface p-7 shadow-sm sm:p-10">
            <p className="text-xs font-bold uppercase tracking-[0.22em] text-accent-text">Start here</p>
            <h2 className="mt-4 max-w-lg font-serif text-3xl leading-tight text-ink">Put your next good read somewhere quiet.</h2>
            <p className="mt-4 max-w-xl leading-7 text-muted">Bring in an article, PDF, or DOCX and Kradle will prepare it for focused sessions.</p>
            <ImportPanel />
          </div>

          <aside className="rounded-[1.75rem] border border-line p-7 sm:p-8">
            <p className="text-xs font-bold uppercase tracking-[0.22em] text-muted">Reading environment</p>
            <h2 className="mt-4 font-serif text-2xl text-ink">Choose your atmosphere.</h2>
            <div className="mt-7 space-y-3 text-sm">
              <div className="flex items-center justify-between rounded-xl border px-4 py-3" style={{ borderColor: THEMES.paper.accent, backgroundColor: THEMES.paper.canvas, color: THEMES.paper.ink }}><span className="font-bold">Paper</span><span className="text-xs" style={{ color: THEMES.paper.accentText }}>Default</span></div>
              <div className="flex items-center justify-between rounded-xl border px-4 py-3" style={{ borderColor: THEMES.sepia.line, backgroundColor: THEMES.sepia.canvas, color: THEMES.sepia.ink }}><span className="font-bold">Sepia</span><span className="text-xs" style={{ color: THEMES.sepia.muted }}>Warm</span></div>
              <div className="flex items-center justify-between rounded-xl border px-4 py-3" style={{ borderColor: THEMES.charcoal.line, backgroundColor: THEMES.charcoal.canvas, color: THEMES.charcoal.ink }}><span className="font-bold">Charcoal</span><span className="text-xs" style={{ color: THEMES.charcoal.muted }}>Soft dark</span></div>
              <div className="flex items-center justify-between rounded-xl border px-4 py-3" style={{ borderColor: THEMES.oled.line, backgroundColor: THEMES.oled.canvas, color: THEMES.oled.ink }}><span className="font-bold">OLED</span><span className="text-xs" style={{ color: THEMES.oled.muted }}>True black</span></div>
            </div>
            <a href="/settings" className="mt-6 inline-block text-sm font-bold text-accent-text hover:text-ink">Manage preferences <span aria-hidden="true">→</span></a>
          </aside>
        </section>
      </div>
    </main>
  );
}
