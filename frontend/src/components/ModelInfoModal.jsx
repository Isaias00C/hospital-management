import { useEffect, useRef } from 'react';
import { X } from 'lucide-react';

const metrics = [
  ['Acurácia', '70,08% (sempre "não readmite": 63,26%)'],
  ['Acurácia balanceada', '66,62%'],
  ['Precisão macro', '0,6759'],
  ['Recall macro', '0,6662'],
  ['F1 macro', '0,6697'],
  ['AUC-ROC', '0,7485'],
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
          <p>O protótipo usa CategoricalNB, uma variante do Naive Bayes para variáveis em categorias. A versão 2.2 recebe cinco informações: idade, índice de Charlson, tipo de atendimento, gravidade do quadro e histórico de internação. A idade é agrupada em seis faixas. O modelo foi treinado só com internações em que o paciente recebeu alta: quem morre no hospital não pode ser readmitido, e manter esses casos fazia o modelo tratar quadros críticos como de baixo risco. Os dados vêm de um conjunto público sintético do Kaggle.</p>
        </section>
        <section>
          <h3>Desempenho no conjunto de teste</h3>
          <p>Avaliação em 2.376 internações de teste (20%), separadas antes do treino. A variante do modelo foi escolhida por validação cruzada só no treino; o teste foi usado uma vez, no final. A escolha histórica das cinco variáveis consultou o teste de uma versão anterior, então os valores ainda podem estar um pouco otimistas. Detalhes em <code>ml/MELHORIA_MODELO.md</code>.</p>
          <div className="metric-table-wrap">
            <table className="metric-table">
              <thead><tr><th scope="col">Métrica</th><th scope="col">Valor</th></tr></thead>
              <tbody>{metrics.map(([name, value]) => <tr key={name}><th scope="row">{name}</th><td>{value}</td></tr>)}</tbody>
            </table>
          </div>
          <p className="method-note"><strong>Matriz de confusão:</strong> dos 1.503 casos sem readmissão, 1.197 foram classificados corretamente e 306 como alto risco. Dos 873 readmitidos, 468 foram identificados (recall de 53,6%) e 405 ficaram como baixo risco.</p>
          <p className="method-note"><strong>Distribuição das classes:</strong> entre quem recebe alta, 63% não são readmitidos e 37% são. Por isso a acurácia deve ser comparada com os 63,26% de quem sempre responde "não readmite"; a acurácia balanceada e o F1 macro descrevem melhor o desempenho nas duas classes.</p>
        </section>
        <section className="method-limit">
          <h3>Limitações de uso</h3>
          <p>Este resultado é uma demonstração acadêmica. Não houve validação clínica externa. No teste, o percentual de risco tende a superestimar os casos mais altos (previsões acima de 80% correspondem a cerca de 79% de readmissão real; entre 60% e 80%, a cerca de 61%). A estimativa pode não representar pessoas ou hospitais fora do conjunto usado no trabalho e não deve orientar condutas de saúde.</p>
        </section>
      </div>
      <div className="dialog-footer"><button type="button" className="button-secondary" onClick={onClose}>Fechar</button></div>
    </dialog>
  );
}
