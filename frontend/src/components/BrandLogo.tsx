interface BrandLogoProps {
  surface?: 'light' | 'dark'
  size?: 'sidebar' | 'auth'
  showWordmark?: boolean
}

export default function BrandLogo({
  surface = 'light',
  size = 'auth',
  showWordmark = true,
}: BrandLogoProps) {
  const markSize = size === 'sidebar' ? 'h-11 w-11' : 'h-10 w-10 sm:h-11 sm:w-11'
  const wordmarkSize = size === 'sidebar' ? 'text-[22px]' : 'text-[22px]'

  return (
    <span className="inline-flex shrink-0 items-center gap-0" aria-label="Cortex ContentStudio">
      <img
        src={surface === 'dark' ? '/logo-mark-light.svg' : '/favicon.svg'}
        alt=""
        className={`${markSize} shrink-0 rounded-lg`}
      />
      {showWordmark && (
        <span className="ml-0.5 flex flex-col justify-center">
          <span className={`${wordmarkSize} font-semibold leading-6 ${surface === 'dark' ? 'text-white' : 'text-slate-950'}`}>
            ortex
          </span>
          <span className={`text-[11px] font-medium leading-4 ${surface === 'dark' ? 'text-white/75' : 'text-slate-600'}`}>
            ContentStudio
          </span>
        </span>
      )}
    </span>
  )
}