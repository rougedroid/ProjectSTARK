import re
from pathlib import Path
from typing import Any
from ..config import Config
from .graph import Graph

_VALID_MODALITIES = frozenset({'statement', 'obligation', 'permission', 'prohibition', 'entitlement', 'definition', 'representation'})
_STOPWORDS = frozenset({'what', 'when', 'where', 'which', 'whom', 'whose', 'that', 'this', 'these', 'those', 'with', 'from', 'into', 'about', 'does', 'have', 'will', 'shall', 'there', 'their', 'agreement', 'contract'})


def _compact_result(result: dict[str, Any]) -> dict[str, Any]:
    """Keep full operator findings while bounding repetitive unprojected/diagnostic lists."""
    out = dict(result)
    for key in ('unprojected_rules', 'diagnostics'):
        items = out.get(key)
        if isinstance(items, list) and len(items) > 8:
            out[f'{key}_count'] = len(items)
            out[key] = items[:8]
    return out


class Reasoner:
    def __init__(self, cfg: Config, graph: Graph | None = None):
        self.cfg = cfg
        self.graph = graph or Graph(cfg)

    def preview_facts(self, document_id: str | None, pdf_path: Path | None = None, limit: int = 40) -> tuple[str | None, list[dict[str, Any]]]:
        neo4j_doc_id = self.graph.resolve_document_id(document_id, pdf_path)
        if not neo4j_doc_id:
            return None, []
        return neo4j_doc_id, self.graph.retrieve(neo4j_doc_id, limit=limit)

    @staticmethod
    def fallback_goal(question: str, facts: list[dict[str, Any]]) -> dict[str, str]:
        tokens = {w for w in re.findall(r'[a-z0-9]+', question.lower()) if len(w) >= 4 and w not in _STOPWORDS}
        best_fact, best_score = None, 0
        for f in facts:
            text = ' '.join(str(f.get(k, '')) for k in ('subject', 'predicate', 'object', 'normalized_text')).lower()
            score = sum(1 for t in tokens if t in text)
            if score > best_score:
                best_score, best_fact = score, f
        if best_fact:
            return {
                'subject': str(best_fact.get('subject') or '?subject').strip() or '?subject',
                'predicate': '?predicate',
                'object': '?object',
                'modality': str(best_fact.get('modality') or 'statement'),
            }
        return {'subject': '?subject', 'predicate': '?predicate', 'object': '?object', 'modality': 'statement'}

    def run(self, goal: dict[str, Any], neo4j_document_id: str | None, raw_document_id: str | None = None) -> dict[str, Any]:
        from neo_reasoning import Controller, Pattern, Workspace
        from neo_reasoning.operators import (
            BackwardChaining,
            CounterexampleRetrieval,
            ForwardInference,
            HypothesisTesting,
            NormativeAnalysis,
            PlanFeasibility,
            RelationComposition,
            StructuredBackwardChaining,
            StructuredForwardInference,
            StructuredHypothesisTesting,
        )

        subj = str(goal.get('subject') or '').strip() or '?subject'
        pred = str(goal.get('predicate') or '').strip() or '?predicate'
        obj = str(goal.get('object') if goal.get('object') is not None else '').strip()
        modality = str(goal.get('modality') or 'statement').strip().lower()
        if modality not in _VALID_MODALITIES:
            modality = 'statement'

        pattern = Pattern(subj, pred, obj)
        doc_ids = [neo4j_document_id] if neo4j_document_id else ([raw_document_id] if raw_document_id else [])

        with self.graph.open(doc_ids) as graph:
            graph.driver.verify_connectivity()
            fact_count = graph.count_facts()
            facts = graph.facts(limit=30)
            matched = graph.match(pattern, limit=25)
            workspace = Workspace(
                goal=pattern,
                document_ids=doc_ids,
                metadata={'include_proposed': True, 'modality': modality},
            )
            controller = Controller()
            for operator in (
                HypothesisTesting(),
                CounterexampleRetrieval(),
                BackwardChaining(),
                ForwardInference(),
                RelationComposition(),
                PlanFeasibility(),
                StructuredHypothesisTesting(),
                StructuredForwardInference(),
                StructuredBackwardChaining(),
                NormativeAnalysis(),
            ):
                controller.register(operator)

            operator_outputs = []
            for action in controller.actions(graph, workspace):
                try:
                    res = controller.execute(graph, workspace, action)
                    operator_outputs.append({'operator': action.operator, 'result': _compact_result(res)})
                except Exception as exc:
                    operator_outputs.append({'operator': action.operator, 'error': str(exc)})

        return {
            'connected': True,
            'neo4j_document_id': neo4j_document_id,
            'document_in_neo4j': bool(neo4j_document_id),
            'fact_count': fact_count,
            'goal': {'subject': pattern.subject, 'predicate': pattern.predicate, 'object': pattern.object, 'modality': modality},
            'matched_propositions': [
                {
                    'proposition_id': p.proposition_id,
                    'triple': list(p.pattern().as_tuple()),
                    'modality': p.modality,
                    'normalized_text': p.normalized_text,
                    'source_quote': p.source_quote,
                    'bindings': bindings,
                }
                for p, bindings in matched
            ],
            'sample_propositions': [
                {
                    'proposition_id': p.proposition_id,
                    'triple': list(p.pattern().as_tuple()),
                    'modality': p.modality,
                    'normalized_text': p.normalized_text,
                }
                for p in facts[:15]
            ],
            'operator_outputs': operator_outputs,
            'executed_operations': len(workspace.history),
            'unresolved_questions': list(workspace.unresolved_questions),
            'diagnostics': [s['error'] for s in operator_outputs if 'error' in s],
        }
