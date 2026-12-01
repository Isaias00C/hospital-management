/**
 * Dicionário de campos, opções e perfis de teste pré-configurados
 * em conformidade estrita com o Contrato de Integração da API.
 */

export const INITIAL_FORM_DATA = {
  age: 68,
  charlson_comorbidity_index: 3,
  encounter_type: 'Emergency',
  disease_severity: 'Moderate',
  is_first_admission: false,
};

export const EMPTY_FORM_DATA = {
  age: '',
  charlson_comorbidity_index: '',
  encounter_type: '',
  disease_severity: '',
  is_first_admission: null,
};

// Casos clínicos pré-configurados para demonstração rápida em banca / testes
export const CLINICAL_PRESETS = [
  {
    id: 'high-risk',
    title: 'Paciente Idoso Crítico (Alto Risco)',
    description: '74 anos, Charlson 4, atendimento de emergência, quadro grave e internação anterior.',
    badge: 'Alto Risco',
    badgeColor: 'rose',
    data: {
      age: 74,
      charlson_comorbidity_index: 4,
      encounter_type: 'Emergency',
      disease_severity: 'Severe',
      is_first_admission: false,
    },
  },
  {
    id: 'low-risk',
    title: 'Paciente Jovem Eletivo (Baixo Risco)',
    description: '32 anos, sem comorbidades, internação hospitalar, quadro leve e primeira internação.',
    badge: 'Baixo Risco',
    badgeColor: 'emerald',
    data: {
      age: 32,
      charlson_comorbidity_index: 0,
      encounter_type: 'Inpatient',
      disease_severity: 'Mild',
      is_first_admission: true,
    },
  },
  {
    id: 'moderate-risk',
    title: 'Paciente Clínico Médio (Risco Moderado)',
    description: '55 anos, Charlson 4, atendimento de emergência, quadro leve e internação anterior.',
    badge: 'Moderado',
    badgeColor: 'amber',
    data: {
      age: 55,
      charlson_comorbidity_index: 4,
      encounter_type: 'Emergency',
      disease_severity: 'Mild',
      is_first_admission: false,
    },
  },
];

export const ENUMS = {
  encounter_type: [
    { value: 'Emergency', label: 'Emergência (Emergency)' },
    { value: 'Inpatient', label: 'Internação Hospitalar (Inpatient)' },
    { value: 'Outpatient', label: 'Ambulatorial (Outpatient)' },
  ],
  disease_severity: [
    { value: 'Mild', label: 'Leve (Mild)' },
    { value: 'Moderate', label: 'Moderada (Moderate)' },
    { value: 'Severe', label: 'Grave (Severe)' },
    { value: 'Critical', label: 'Crítica (Critical)' },
  ],
};
