const API_BASE_URL = (import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '');

function requestSignal(signal, controller) {
  return signal ? AbortSignal.any([signal, controller.signal]) : controller.signal;
}

function validPrediction(data) {
  const validProbability = (value) => Number.isFinite(value) && value >= 0 && value <= 1;
  return data && [0, 1].includes(data.predicted_class) &&
    typeof data.class_label === 'string' && typeof data.recommendation === 'string' &&
    typeof data.model_version === 'string' && validProbability(data.risk_score_percent / 100) &&
    Number.isFinite(data.risk_score_percent) && validProbability(data.probabilities?.['0']) &&
    validProbability(data.probabilities?.['1']);
}

export async function requestPrediction(formData, signal, onSlowWarning) {
  const controller = new AbortController();
  const slowTimer = setTimeout(() => onSlowWarning?.(), 4000);
  const timeout = setTimeout(() => controller.abort(), 60000);

  try {
    const response = await fetch(`${API_BASE_URL}/api/v1/predict/readmission-30d`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(formData),
      signal: requestSignal(signal, controller),
    });

    let data;
    try {
      data = await response.json();
    } catch (error) {
      if (error.name === 'AbortError') throw error;
    }
    if (response.status === 422) {
      return { success: false, status: 422, message: 'Revise os dados do formulário.', details: data?.detail };
    }
    if (response.status === 503 && typeof data?.detail === 'string') {
      return { success: false, status: 503, message: 'O cálculo está temporariamente indisponível. Tente novamente em alguns instantes.' };
    }
    if (!response.ok) {
      return { success: false, status: response.status, message: 'Tente novamente. Os dados preenchidos foram mantidos.' };
    }
    if (!validPrediction(data)) {
      return { success: false, status: response.status, message: 'Tente novamente mais tarde. Os dados preenchidos foram mantidos.' };
    }
    return { success: true, data };
  } catch {
    if (controller.signal.aborted) {
      return { success: false, status: 408, message: 'O cálculo demorou mais que o esperado. Tente novamente.' };
    }
    return { success: false, status: 0, message: 'Verifique sua conexão e tente novamente. Os dados preenchidos foram mantidos.' };
  } finally {
    clearTimeout(slowTimer);
    clearTimeout(timeout);
  }
}
