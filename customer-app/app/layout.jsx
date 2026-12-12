import Link from "next/link";
import "./globals.css";

export const metadata = { title: "ClaimDesk — claims without the misery" };
export const viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        <header className="sticky top-0 z-10 border-b border-slate-200 bg-white/80 backdrop-blur">
          <div className="mx-auto flex max-w-2xl items-center justify-between px-4 py-3">
            <Link href="/" className="flex items-center gap-2 font-bold">
              <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-emerald-500 text-white">C</span>
              ClaimDesk
            </Link>
            <nav className="flex gap-4 text-sm font-medium text-slate-600">
              <Link href="/file" className="hover:text-indigo-600">File a claim</Link>
              <Link href="/track" className="hover:text-indigo-600">Track</Link>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-2xl px-4 py-6">{children}</main>
      </body>
    </html>
  );
}
