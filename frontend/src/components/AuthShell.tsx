import { CalendarDays, Check, ClipboardCheck, Palette } from 'lucide-react'
import type { ReactNode } from 'react'
import BrandLogo from './BrandLogo'

/** Shared authentication layout for the login and registration forms. */
export default function AuthShell({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <div className="grid min-h-screen bg-page lg:grid-cols-[minmax(480px,1.08fr)_minmax(420px,0.92fr)]">
      <aside className="hidden overflow-hidden border-r border-slate-200/80 bg-[#f1f5f1] p-12 text-slate-900 lg:flex lg:flex-col lg:justify-between">
        <div className="flex items-center gap-3">
          <BrandLogo size="auth" />
        </div>

        <div className="my-12">
          <p className="mb-4 text-xs font-medium text-slate-400">From brief to scheduled</p>
          <h2 className="max-w-lg text-[38px] font-semibold leading-[1.08] tracking-tight">
            Shape every piece in your brand's voice
          </h2>

          <div className="mt-10 max-w-[520px] rounded-xl border border-slate-200 bg-white p-3 shadow-[0_8px_24px_rgba(38,54,49,0.08)]">
            <div className="rounded-lg border border-slate-200 bg-white p-5 text-slate-950">
              <div className="flex items-center justify-between border-b border-slate-200 pb-4">
                <div>
                  <p className="text-xs font-medium text-slate-500">Campaign draft</p>
                  <p className="mt-1 text-sm font-semibold">Spring launch</p>
                </div>
                <span className="rounded-md bg-emerald-50 px-2 py-1 text-xs font-medium text-emerald-700 ring-1 ring-inset ring-emerald-200">Approved</span>
              </div>
              <div className="grid grid-cols-[40px_1fr] gap-3 py-5">
                <div className="flex h-10 w-10 items-center justify-center rounded-md bg-slate-100 text-slate-600">
                  <Palette className="h-4 w-4" />
                </div>
                <div>
                  <p className="text-sm font-medium">Clear, practical, direct</p>
                  <p className="mt-1 text-xs leading-5 text-slate-500">A concise product story with the product details intact</p>
                </div>
              </div>
              <div className="grid grid-cols-3 gap-2 border-t border-slate-200 pt-4">
                <span className="flex items-center gap-2 text-xs text-slate-600"><Check className="h-3.5 w-3.5 text-emerald-600" /> Brand voice</span>
                <span className="flex items-center gap-2 text-xs text-slate-600"><ClipboardCheck className="h-3.5 w-3.5 text-forest-700" /> Reviewed</span>
                <span className="flex items-center gap-2 text-xs text-slate-600"><CalendarDays className="h-3.5 w-3.5 text-slate-600" /> Scheduled</span>
              </div>
            </div>
          </div>
        </div>

        <p className="text-xs text-slate-500">Brand voice, review and publishing calendar in one workspace</p>
      </aside>

      <div className="flex items-center justify-center px-6 py-12">
        <div className="animate-fade-in-up w-full max-w-sm">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <BrandLogo size="auth" />
          </div>
          <h1 className="text-[26px] font-semibold leading-8 text-slate-950">{title}</h1>
          <p className="mt-2 text-sm leading-6 text-slate-500">{subtitle}</p>
          <div className="mt-8">{children}</div>
        </div>
      </div>
    </div>
  )
}
