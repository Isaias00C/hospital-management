import { HelpCircle, AlertCircle } from 'lucide-react';
import FieldSelect from './FieldSelect';
import { fieldErrorProps } from '../constants/validation';

function NumberField({ field, label, min, max, placeholder, hint, formData, onChange, errors }) {
  return (
    <div>
      <label className="input-label" htmlFor={field}>{label}</label>
      <input
        id={field}
        name={field}
        type="number"
        min={min}
        max={max}
        value={formData[field] ?? ''}
        onChange={(event) => onChange(field, event.target.value === '' ? '' : Number(event.target.value))}
        className={'input-field' + (errors[field] ? ' input-field-error' : '')}
        placeholder={placeholder}
        {...fieldErrorProps(errors, field)}
      />
      {errors[field] ? (
        <p id={field + '-error'} className="text-xs text-rose-600 mt-1 flex items-center gap-1">
          <AlertCircle className="w-3.5 h-3.5" aria-hidden="true" /> {errors[field]}
        </p>
      ) : (
        <p className="text-[11px] text-slate-400 mt-1">{hint}</p>
      )}
    </div>
  );
}

export default function AssessmentFields({ formData, onChange, errors = {} }) {
  const shared = { formData, onChange, errors };
  const isElderly = Number(formData.age) >= 65;

  return (
    <div className="space-y-6">
      <div className="border-b border-slate-200 pb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 tabIndex={-1}>Dados da avaliação</h2>
          <p className="text-xs text-slate-500 mt-1">
            Cinco informações do paciente e da internação atual são suficientes para a estimativa.
          </p>
        </div>
        {isElderly && (
          <span className="badge-chip bg-amber-50 text-amber-700 border border-amber-200">
            Pessoa idosa (65 anos ou mais)
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
        <NumberField {...shared} field="age" label="Idade (anos) *" min="0" max="110"
          placeholder="Ex: 68" hint="Válido entre 0 e 110 anos" />

        <div>
          <div className="flex items-center justify-between mb-1.5">
            <label className="input-label mb-0" htmlFor="charlson_comorbidity_index">
              Índice de Charlson (CCI) *
            </label>
            <div className="group relative cursor-pointer text-slate-400 hover:text-slate-600">
              <HelpCircle className="w-3.5 h-3.5" aria-hidden="true" />
              <div className="absolute right-0 bottom-full mb-1 hidden group-hover:block w-64 p-2 bg-slate-900 text-slate-100 text-[11px] rounded shadow-lg z-20">
                Escore de comorbidades prévias (0 = sem comorbidades graves, 1-2 = leve, ≥3 = grave).
              </div>
            </div>
          </div>
          <input
            id="charlson_comorbidity_index"
            name="charlson_comorbidity_index"
            type="number"
            min="0"
            max="15"
            value={formData.charlson_comorbidity_index ?? ''}
            onChange={(event) =>
              onChange('charlson_comorbidity_index', event.target.value === '' ? '' : Number(event.target.value))
            }
            className={'input-field' + (errors.charlson_comorbidity_index ? ' input-field-error' : '')}
            placeholder="0 a 15"
            {...fieldErrorProps(errors, 'charlson_comorbidity_index')}
          />
          {errors.charlson_comorbidity_index ? (
            <p id="charlson_comorbidity_index-error" className="mt-1 text-xs text-rose-700">
              {errors.charlson_comorbidity_index}
            </p>
          ) : (
            <p className="text-[11px] text-slate-400 mt-1">Escala de 0 a 15</p>
          )}
        </div>

        <div>
          <label className="input-label" htmlFor="encounter_type">Tipo de Atendimento *</label>
          <FieldSelect field="encounter_type" value={formData.encounter_type} onChange={onChange} errors={errors} />
        </div>

        <div>
          <label className="input-label" htmlFor="disease_severity">Gravidade do Quadro *</label>
          <FieldSelect field="disease_severity" value={formData.disease_severity} onChange={onChange} errors={errors} />
        </div>

        <div>
          <label className="input-label" htmlFor="is_first_admission">É a primeira internação? *</label>
          <FieldSelect
            field="is_first_admission"
            value={formData.is_first_admission == null ? '' : String(formData.is_first_admission)}
            onChange={(field, value) => onChange(field, value === 'true')}
            errors={errors}
            options={[{ value: 'true', label: 'Sim' }, { value: 'false', label: 'Não' }]}
          />
        </div>
      </div>
    </div>
  );
}
