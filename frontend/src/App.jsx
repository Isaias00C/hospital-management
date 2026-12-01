import React, { useState, useEffect, useRef } from 'react';
import Navbar from './components/Navbar';
import AssessmentFields from './components/AssessmentFields';
import ResultCard from './components/ResultCard';
import ModelInfoModal from './components/ModelInfoModal';
import ReadmissionWindow from './components/ReadmissionWindow';
import { AssessmentHero, AssessmentGuide } from './components/AssessmentLanding';
import { ExampleCases, ExampleCaseDialog } from './components/ExampleCases';
import { checkBackendHealth, requestPrediction } from './services/api';
import { validateForm } from './constants/validation';
import { EMPTY_FORM_DATA } from './constants/fields';
import {
  ChevronRight,
  Loader2,
  AlertCircle,
  Clock,
  ClipboardList,
  RotateCcw,
} from 'lucide-react';

export default function App() {
  const [formData, setFormData] = useState(EMPTY_FORM_DATA);
  const [assessmentStarted, setAssessmentStarted] = useState(false);
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);
  const [slowColdStart, setSlowColdStart] = useState(false);
  const [apiError, setApiError] = useState(null);
  const [result, setResult] = useState(null);
  const [backendStatus, setBackendStatus] = useState('checking');
  const [isModalOpen, setIsModalOpen] = useState(false);

  const [fieldToFocus, setFieldToFocus] = useState(null);
  const prediction = useRef(null);
  const healthCheck = useRef(null);
  const caseDialog = useRef(null);
  const [assessmentFocus, setAssessmentFocus] = useState(0);

  useEffect(() => {
    if (!assessmentFocus) return;
    document.getElementById('avaliacao')?.scrollIntoView({ block: 'start' });
    document.getElementById('assessment-title')?.focus({ preventScroll: true });
  }, [assessmentFocus]);

  const openAssessment = () => {
    setAssessmentStarted(true);
    setAssessmentFocus((request) => request + 1);
  };

  useEffect(() => {
    if (fieldToFocus) document.getElementById(fieldToFocus.id)?.focus();
  }, [fieldToFocus]);

  // Checagem de conectividade do backend
  const checkHealth = async () => {
    healthCheck.current?.abort();
    const controller = new AbortController();
    healthCheck.current = controller;
    setBackendStatus('checking');
    const status = await checkBackendHealth(controller.signal);
    if (healthCheck.current === controller) setBackendStatus(status);
  };

  useEffect(() => {
    checkHealth();
    return () => {
      healthCheck.current?.abort();
      prediction.current?.abort();
      healthCheck.current = null;
      prediction.current = null;
    };
  }, []);

  const invalidatePrediction = () => {
    prediction.current?.abort();
    prediction.current = null;
    setResult(null);
    setLoading(false);
    setSlowColdStart(false);
    setApiError(null);
  };

  const showFieldErrors = (nextErrors) => {
    setErrors(nextErrors);
    const field = Object.keys(nextErrors)[0];
    if (field) setFieldToFocus({ id: field });
  };

  const handleChange = (field, value) => {
    invalidatePrediction();
    setFormData((prev) => ({
      ...prev,
      [field]: value,
    }));
    // Limpa erro do campo alterado
    if (errors[field]) {
      setErrors((prev) => {
        const updated = { ...prev };
        delete updated[field];
        return updated;
      });
    }
  };

  // Carrega casos pré-configurados
  const handleLoadPreset = (preset) => {
    caseDialog.current?.close();
    invalidatePrediction();
    setFormData(preset.data);
    openAssessment();
    setErrors({});
  };

  const handleReset = () => {
    invalidatePrediction();
    setFormData(EMPTY_FORM_DATA);
    openAssessment();
    setErrors({});
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (prediction.current) return;
    invalidatePrediction();

    const nextErrors = validateForm(formData);
    showFieldErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      setApiError('Revise os campos indicados para calcular o risco.');
      return;
    }

    const controller = new AbortController();
    prediction.current = controller;
    setLoading(true);

    // Constrói payload de acordo com os tipos esperados pelo Pydantic
    const payload = {
      age: Number(formData.age),
      charlson_comorbidity_index: Number(formData.charlson_comorbidity_index),
      encounter_type: formData.encounter_type,
      disease_severity: formData.disease_severity,
      is_first_admission: formData.is_first_admission,
    };

    const res = await requestPrediction(payload, controller.signal, () => {
      if (prediction.current === controller) setSlowColdStart(true);
    });
    if (prediction.current !== controller) return;
    prediction.current = null;
    setLoading(false);
    setSlowColdStart(false);

    if (res.success) {
      if (backendStatus !== 'ok') checkHealth();
      setResult({ data: res.data, input: payload });
    } else {
      if (res.status === 503) checkHealth();
      if (res.status === 422 && Array.isArray(res.details)) {
        const fieldErrors = {};
        for (const detail of res.details) {
          const field = detail.loc?.[1];
          if (field in formData) fieldErrors[field] = 'Revise o valor deste campo.';
        }
        showFieldErrors(fieldErrors);
      }
      setApiError(res.message);
    }
  };

  useEffect(() => {
    if (result) document.getElementById('resultado-clinico')?.focus();
  }, [result]);

  return (
    <div className="app-shell" id="topo">
      <Navbar
        backendStatus={backendStatus}
        onRefreshHealth={checkHealth}
        onOpenModelInfo={() => setIsModalOpen(true)}
      />

      <main className="workspace">
        <AssessmentHero onStart={openAssessment} onShowCases={() => caseDialog.current?.showModal()} started={assessmentStarted} />

        <section className="assessment-zone" id="avaliacao" aria-labelledby="assessment-title">
          <div className="assessment-heading print:hidden">
            <div>
              <h2 id="assessment-title" tabIndex={-1}>Avaliação de readmissão</h2>
              <p>Use dados fictícios nesta demonstração acadêmica.</p>
            </div>
          </div>

          <div className="assessment-layout">
            <div className="assessment-content">
              {backendStatus === 'offline' || backendStatus === 'degraded' ? (
                <div className="notice notice-warning print:hidden" role="status">
                  <AlertCircle size={18} aria-hidden="true" />
                  <div>
                    <strong>{backendStatus === 'degraded' ? 'Modelo indisponível' : 'API sem resposta'}</strong>
                    <p>{backendStatus === 'degraded'
                      ? 'O servidor respondeu, mas o modelo ainda não foi carregado.'
                      : 'Você pode preencher os campos enquanto verifica a conexão.'}</p>
                  </div>
                  <button type="button" onClick={checkHealth} className="text-action">Verificar</button>
                </div>
              ) : null}

              {slowColdStart && (
                <div className="notice notice-warning print:hidden" role="status">
                  <Clock size={18} aria-hidden="true" />
                  <div><strong>Aguardando a API</strong><p>A primeira resposta pode demorar se o servidor estiver iniciando.</p></div>
                </div>
              )}

              {apiError && (
                <div className="notice notice-error print:hidden" role="alert">
                  <AlertCircle size={18} aria-hidden="true" />
                  <div><strong>Revise a avaliação</strong><p>{apiError}</p></div>
                </div>
              )}

              {!assessmentStarted ? (
                <div className="assessment-start print:hidden">
                  <span className="guide-icon"><ClipboardList size={25} aria-hidden="true" /></span>
                  <h3>Comece uma nova avaliação</h3>
                  <p>Preencha os campos com valores fictícios ou escolha um caso de exemplo para começar com os dados preenchidos.</p>
                  <button type="button" className="button-primary" onClick={openAssessment}>
                    Começar com campos vazios <ChevronRight size={17} aria-hidden="true" />
                  </button>
                </div>
              ) : (
                <form className="assessment-form print:hidden" onSubmit={handleSubmit} noValidate aria-busy={loading}>
                  <div className="form-body">
                    <div className="step-content">
                      <AssessmentFields formData={formData} onChange={handleChange} errors={errors} />
                    </div>
                  </div>

                  <div className="form-actions">
                    <button type="button" className="button-secondary" onClick={handleReset}>
                      <RotateCcw size={16} aria-hidden="true" /> Limpar formulário
                    </button>
                    <button type="submit" className="button-primary" disabled={loading}>
                      {loading ? <><Loader2 size={17} className="animate-spin" aria-hidden="true" /> Calculando…</> : 'Calcular risco'}
                    </button>
                  </div>
                </form>
              )}

              {result && <ResultCard result={result.data} formData={result.input} onReset={handleReset} />}
            </div>

            <aside className="assessment-rail print:hidden" aria-label="Casos de demonstração">
              <ExampleCases onSelect={handleLoadPreset} formData={formData} assessmentStarted={assessmentStarted} />
              <ReadmissionWindow />
            </aside>
          </div>
        </section>

        <AssessmentGuide />
      </main>

      <footer className="app-footer print:hidden">
        <span>HospPredict · Projeto acadêmico do IFCE</span>
        <button type="button" onClick={() => setIsModalOpen(true)}>Metodologia e limitações</button>
      </footer>

      <ModelInfoModal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} />
      <ExampleCaseDialog dialogRef={caseDialog} onSelect={handleLoadPreset} formData={formData} assessmentStarted={assessmentStarted} />
    </div>
  );
}
