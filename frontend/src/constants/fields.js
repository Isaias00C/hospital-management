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
    title: 'Pessoa idosa em emergência',
    description: '74 anos, Charlson 4, atendimento de emergência, quadro grave e internação anterior.',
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
    title: 'Primeira internação',
    description: '32 anos, sem comorbidades, internação hospitalar, quadro leve e primeira internação.',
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
    title: 'Internação anterior',
    description: '55 anos, Charlson 4, atendimento de emergência, quadro leve e internação anterior.',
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
    { value: 'Emergency', label: 'Emergência' },
    { value: 'Inpatient', label: 'Internação hospitalar' },
    { value: 'Outpatient', label: 'Ambulatorial' },
  ],
  disease_severity: [
    { value: 'Mild', label: 'Leve' },
    { value: 'Moderate', label: 'Moderada' },
    { value: 'Severe', label: 'Grave' },
    { value: 'Critical', label: 'Crítica' },
  ],
};
