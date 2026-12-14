import type { ReactNode } from 'react'

import { Button, ButtonLink } from '../components/Button'
import { ShieldMark } from '../components/ShieldMark'

function FallbackShell({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className="mx-auto flex min-h-dvh max-w-form flex-col justify-center gap-6 px-4">
      <title>{`${title} · ShieldBank`}</title>
      <ShieldMark className="size-8" />
      {children}
    </main>
  )
}

export function NotFoundPage() {
  return (
    <FallbackShell title="Pagina nu există">
      <h1 className="text-heading font-semibold">Pagina nu există</h1>
      <p>Adresa nu duce nicăieri în ShieldBank. Verifică linkul sau întoarce-te la conturi.</p>
      <ButtonLink to="/conturi" className="self-start">
        Mergi la conturi
      </ButtonLink>
    </FallbackShell>
  )
}

export function CrashPage() {
  return (
    <FallbackShell title="Eroare">
      <h1 className="text-heading font-semibold">Pagina s-a oprit</h1>
      <p>A apărut o eroare în pagină. Datele tale din bancă nu au fost atinse. Reîncarcă pagina.</p>
      <Button className="self-start" onClick={() => window.location.reload()}>
        Reîncarcă pagina
      </Button>
    </FallbackShell>
  )
}
