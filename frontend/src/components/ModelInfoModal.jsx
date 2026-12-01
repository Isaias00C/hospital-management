import { useEffect, useRef } from 'react';
import { X } from 'lucide-react';

const metrics = [
  ['Acurácia', '67,12%'],
  ['F1 macro', '0,6263'],
  ['AUC-ROC', '0,6855'],
  ['Precisão macro', 'Pendente de reprodução'],
  ['Recall macro', 'Pendente de reprodução'],
];

export default function ModelInfoModal({ isOpen, onClose }) {
  const dialog = useRef(null);

  useEffect(() => {
    const element = dialog.current;
    if (isOpen && !element.open) element.showModal();
    if (!isOpen && element.open) element.close();
  }, [isOpen]);

  return (
    <dialog ref={dialog} className="info-dialog print:hidden" aria-labelledby="model-info-title"
      onCancel={(event) => { event.preventDefault(); onClose(); }}>
      <div className="dialog-heading">
        <div>
          <p className="dialog-overline">Projeto acadêmico · IFCE</p>
          <h2 id="model-info-title">Metodologia e limites</h2>
        </div>
        <button type="button" className="icon-action" onClick={onClose} aria-label="Fechar metodologia">
          <X size={20} aria-hidden="true" />
        </button>
      </div>
      <div className="dialog-content">
        <section>
          <h3>Como a estimativa é produzida</h3>
          <p>O protótipo usa GaussianNB após imputação, padronização e codificação das categorias. A versão 2.0 recebe cinco informações: idade, índice de Charlson, tipo de atendimento, gravidade do quadro e histórico de internação. Os dados vêm de um conjunto público sintético do Kaggle.</p>
        </section>
        <section>
          <h3>Desempenho registrado para a versão enxuta</h3>
          <p>Resultados documentados em <code>ml/SELECAO_VARIAVEIS.md</code> para 2.643 registros de teste (20%). A escolha histórica de cinco variáveis consultou o desempenho nesse teste, então os valores podem estar otimistas. A avaliação precisa ser reproduzida com os CSVs originais.</p>
          <div className="metric-table-wrap">
            <table className="metric-table">
              <thead><tr><th scope="col">Métrica</th><th scope="col">Valor</th></tr></thead>
              <tbody>{metrics.map(([name, value]) => <tr key={name}><th scope="row">{name}</th><td>{value}</td></tr>)}</tbody>
            </table>
          </div>
          <p className="method-note"><strong>Matriz de confusão:</strong> não registrada para o artefato v2.0. A matriz da versão anterior não representa este modelo.</p>
          <p className="method-note"><strong>Distribuição das classes:</strong> aproximadamente 67% sem readmissão e 33% com readmissão no conjunto descrito pela equipe; a contagem exata da avaliação v2.0 depende da reprodução dos dados.</p>
        </section>
        <section className="method-limit">
          <h3>Limitações de uso</h3>
          <p>Este resultado é uma demonstração acadêmica. Não houve validação clínica externa nem avaliação de calibração. A estimativa pode não representar pessoas ou hospitais fora do conjunto usado no trabalho e não deve orientar condutas de saúde.</p>
        </section>
      </div>
      <div className="dialog-footer"><button type="button" className="button-secondary" onClick={onClose}>Fechar</button></div>
    </dialog>
  );
}
