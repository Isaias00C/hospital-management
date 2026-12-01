import FieldSelect from './FieldSelect';

function NumberField({ field, label, min, max, hint, formData, onChange, errors }) {
  const error = errors[field];
  const descriptionId = `${field}-${error ? 'error' : 'hint'}`;
  return (
    <div className="field-group">
      <label className="input-label" htmlFor={field}>{label} <span aria-hidden="true">*</span></label>
      <input id={field} name={field} type="number" inputMode="numeric" step="1"
        min={min} max={max} required autoComplete="off"
        value={formData[field] ?? ''}
        onChange={(event) => onChange(field, event.target.value === '' ? '' : Number(event.target.value))}
        className={'input-field' + (error ? ' input-field-error' : '')}
        aria-invalid={error ? 'true' : undefined} aria-describedby={descriptionId}
      />
      <p id={descriptionId} className={error ? 'field-error' : 'field-help'}>{error || hint}</p>
    </div>
  );
}

export default function AssessmentFields({ formData, onChange, errors = {} }) {
  const isElderly = Number.isInteger(formData.age) && formData.age >= 65 && formData.age <= 110;
  return (
    <div className="assessment-fields">
      <div className="fields-heading">
        <div>
          <p className="workspace-kicker">Avaliação · 5 informações</p>
          <h2>Dados para a estimativa</h2>
          <p>Preencha os cinco campos com dados fictícios. Você pode editar um caso de exemplo antes de calcular.</p>
        </div>
        {isElderly && <span className="age-note">65 anos ou mais</span>}
      </div>
      <div className="fields-grid">
        <NumberField field="age" label="Idade" min="0" max="110" hint="Em anos, de 0 a 110." {...{ formData, onChange, errors }} />
        <NumberField field="charlson_comorbidity_index" label="Índice de Charlson" min="0" max="15"
          hint="Pontuação de comorbidades registrada, de 0 a 15." {...{ formData, onChange, errors }} />
        <div className="field-group">
          <label className="input-label" htmlFor="encounter_type">Tipo de atendimento <span aria-hidden="true">*</span></label>
          <FieldSelect field="encounter_type" value={formData.encounter_type} onChange={onChange} errors={errors} />
        </div>
        <div className="field-group">
          <label className="input-label" htmlFor="disease_severity">Gravidade do quadro <span aria-hidden="true">*</span></label>
          <FieldSelect field="disease_severity" value={formData.disease_severity} onChange={onChange} errors={errors} />
        </div>
        <div className="field-group">
          <label className="input-label" htmlFor="is_first_admission">Primeira internação? <span aria-hidden="true">*</span></label>
          <FieldSelect field="is_first_admission"
            value={formData.is_first_admission == null ? '' : String(formData.is_first_admission)}
            onChange={(field, value) => onChange(field, value === 'true')}
            errors={errors} options={[{ value: 'true', label: 'Sim' }, { value: 'false', label: 'Não' }]} />
        </div>
      </div>
    </div>
  );
}
