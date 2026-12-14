import type { ButtonHTMLAttributes } from 'react'
import { Link, type LinkProps } from 'react-router'

type Variant = 'primary' | 'secondary' | 'inverse' | 'quiet'

const BASE =
  'inline-flex h-11 items-center justify-center gap-2 rounded-control text-body font-semibold whitespace-nowrap transition-colors duration-200'

const VARIANTS: Record<Variant, string> = {
  primary: 'px-5 bg-primary text-surface hover:bg-primary-hover disabled:bg-muted',
  secondary:
    'px-5 border border-muted bg-surface text-primary hover:border-primary disabled:text-muted disabled:hover:border-muted',
  inverse: 'px-5 bg-surface text-primary hover:bg-line',
  quiet: 'text-primary underline-offset-4 hover:underline disabled:text-muted',
}

function classesFor(variant: Variant, className = ''): string {
  return `${BASE} ${VARIANTS[variant]} ${className}`
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
}

export function Button({ variant = 'primary', className, type = 'button', ...rest }: ButtonProps) {
  return <button type={type} className={classesFor(variant, className)} {...rest} />
}

interface ButtonLinkProps extends LinkProps {
  variant?: Variant
}

export function ButtonLink({ variant = 'primary', className, ...rest }: ButtonLinkProps) {
  return <Link className={classesFor(variant, className)} {...rest} />
}
