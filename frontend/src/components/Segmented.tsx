interface SegmentedProps<Value extends string | number> {
  legend: string
  name: string
  options: { value: Value; label: string }[]
  value: Value
  onChange: (value: Value) => void
}

export function Segmented<Value extends string | number>({
  legend,
  name,
  options,
  value,
  onChange,
}: SegmentedProps<Value>) {
  return (
    <fieldset>
      <legend className="text-label font-semibold">{legend}</legend>
      <div className="mt-2 flex overflow-hidden rounded-control border border-muted">
        {options.map((option) => (
          <label
            key={option.value}
            className="flex h-11 flex-1 cursor-pointer items-center justify-center border-muted px-4 whitespace-nowrap transition-colors duration-200 not-first:border-l has-checked:bg-primary has-checked:font-semibold has-checked:text-surface has-focus-visible:outline-2 has-focus-visible:-outline-offset-4 has-focus-visible:outline-primary has-checked:has-focus-visible:outline-surface md:flex-none"
          >
            <input
              type="radio"
              name={name}
              value={option.value}
              checked={value === option.value}
              onChange={() => onChange(option.value)}
              className="sr-only"
            />
            {option.label}
          </label>
        ))}
      </div>
    </fieldset>
  )
}
