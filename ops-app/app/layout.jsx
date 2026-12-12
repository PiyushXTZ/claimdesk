import Link from "next/link";
import "./globals.css";

export const metadata = { title: "ClaimDesk Ops" };
export const viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-100 text-slate-900 antialiased">
        <header className="sticky top-0 z-10 border-b border-slate-700 bg-slate-900 text-white">
          <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
            <Link href="/queue" className="flex items-center gap-2 font-bold">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-sky-400 to-indigo-500 text-slate-900">C</span>
              ClaimDesk <span className="rounded bg-sky-500/20 px-1.5 py-0.5 text-xs font-medium text-sky-300">OPS</span>
            </Link>
            <nav className="flex gap-4 text-sm font-medium text-slate-300">
              <Link href="/queue" className="hover:text-white">Queue</Link>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-7xl px-4 py-6">{children}</main>
      </body>
    </html>
  );
}
