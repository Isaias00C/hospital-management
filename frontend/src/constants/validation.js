import { ENUMS } from './fields.js';

const numericFields = {
  age: ['Idade', 0, 110],
  charlson_comorbidity_index: ['Índice de Charlson', 0, 15],
};

export function validateForm(data) {
  const errors = {};
  for (const [field, [label, min, max]] of Object.entries(numericFields)) {
    const value = data[field];
    const missing = value == null || value === '';
    if (missing || !Number.isInteger(value) || value < min || value > max) {
      errors[field] = `${label}: informe um número inteiro entre ${min} e ${max}.`;
    }
  }
  for (const [field, options] of Object.entries(ENUMS)) {
    if (!options.some(({ value }) => value === data[field])) errors[field] = 'Selecione uma opção.';
  }
  if (typeof data.is_first_admission !== 'boolean') errors.is_first_admission = 'Selecione Sim ou Não.';
  return errors;
}

export function fieldErrorProps(errors, field) {
  if (!errors[field]) return {};
  return { 'aria-invalid': true, 'aria-describedby': `${field}-error` };
}
