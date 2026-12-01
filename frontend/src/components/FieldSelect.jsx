import { ENUMS } from '../constants/fields';

export default function FieldSelect({ field, value, onChange, errors, options = ENUMS[field] }) {
  const error = errors[field];
  return (
    <>
      <select
        id={field}
        name={field}
        required
        autoComplete="off"
        value={value ?? ''}
        onChange={(event) => onChange(field, event.target.value)}
        className={'input-field' + (error ? ' input-field-error' : '')}
        aria-invalid={error ? 'true' : undefined}
        aria-describedby={error ? `${field}-error` : undefined}
      >
        <option value="" disabled>Selecione uma opção</option>
        {options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
      </select>
      {error && <p id={field + '-error'} className="field-error">{error}</p>}
    </>
  );
}
