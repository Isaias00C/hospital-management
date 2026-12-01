import { FileDown, RotateCcw } from 'lucide-react';

const formatPercent = new Intl.NumberFormat('pt-BR', {
  style: 'percent',
  maximumFractionDigits: 1,
});

function ProbabilityRow({ label, value, tone }) {
  return (
    <div className="probability-row">
      <div><span>{label}</span><strong>{formatPercent.format(value)}</strong></div>
      <div className="probability-track" aria-hidden="true">
        <span className={'probability-fill ' + tone} style={{ width: (value * 100) + '%' }} />
      </div>
    </div>
  );
}

export default function ResultCard({ result, formData, onReset }) {
  const observations = [];
  if (formData.age >= 65) observations.push(formData.age + ' anos');
  if (formData.charlson_comorbidity_index >= 3) observations.push('Charlson informado: ' + formData.charlson_comorbidity_index);
  if (formData.disease_severity === 'Severe' || formData.disease_severity === 'Critical') {
    observations.push('Quadro ' + (formData.disease_severity === 'Severe' ? 'grave' : 'crítico'));
  }
  if (formData.encounter_type === 'Emergency') observations.push('Atendimento de emergência');
  if (formData.is_first_admission === false) observations.push('Internação anterior informada');

  return (
    <section className="result-panel" id="resultado-clinico" tabIndex={-1} aria-labelledby="result-title">
      <header className="result-header">
        <div>
          <p className="workspace-kicker">Estimativa para até 30 dias após a alta</p>
          <h2 id="result-title">{result.class_label}</h2>
          <p>Classificação do protótipo · Modelo v{result.model_version}</p>
        </div>
        <div className={'result-score ' + (result.predicted_class === 1 ? 'risk-high' : 'risk-low')}>
          <strong>{result.risk_score_percent}%</strong>
          <span>Estimativa do modelo</span>
        </div>
      </header>

      <div className="result-body">
        <div className="probabilities">
          <h3>Estimativas por classe</h3>
          <ProbabilityRow label="Sem readmissão" value={result.probabilities['0']} tone="fill-muted" />
          <ProbabilityRow label="Com readmissão" value={result.probabilities['1']} tone={result.predicted_class === 1 ? 'fill-high' : 'fill-accent'} />
        </div>
        <div className="result-note">
          <h3>Como ler este resultado</h3>
          <p>{result.recommendation}</p>
          <p className="result-disclaimer">O percentual é uma saída de um protótipo acadêmico treinado com dados sintéticos. Não é uma probabilidade clínica validada para uso individual.</p>
        </div>
        {observations.length > 0 && (
          <div className="result-factors">
            <h3>Observações sobre o preenchimento</h3>
            <p>Estas observações seguem regras da interface. Elas não explicam a decisão do modelo.</p>
            <ul>{observations.map((observation) => <li key={observation}>{observation}</li>)}</ul>
          </div>
        )}
      </div>

      <div className="form-actions print:hidden">
        <button type="button" className="button-secondary" onClick={onReset}><RotateCcw size={16} aria-hidden="true" /> Nova avaliação</button>
        <button type="button" className="button-primary" onClick={() => window.print()}><FileDown size={17} aria-hidden="true" /> Imprimir relatório</button>
      </div>
    </section>
  );
}
