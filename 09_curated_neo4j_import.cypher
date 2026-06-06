// Neo4j import script for curated ESRD PubMed knowledge graph
// Put these files in Neo4j's import directory before running:
//   09_curated_pubmed_graph_nodes_esrd.csv
//   09_curated_pubmed_graph_edges_esrd.csv

CREATE CONSTRAINT curated_entity_key IF NOT EXISTS
FOR (e:CuratedEntity) REQUIRE e.key IS UNIQUE;

LOAD CSV WITH HEADERS FROM 'file:///09_curated_pubmed_graph_nodes_esrd.csv' AS row
MERGE (e:CuratedEntity {key: row.entity_key})
SET e.node_id = row.node_id,
    e.name = row.entity_name,
    e.type = row.entity_type,
    e.degree = toInteger(row.degree),
    e.weighted_degree = toFloat(row.weighted_degree),
    e.core_edge_count = toInteger(row.core_edge_count),
    e.supporting_edge_count = toInteger(row.supporting_edge_count);

LOAD CSV WITH HEADERS FROM 'file:///09_curated_pubmed_graph_edges_esrd.csv' AS row
MATCH (source:CuratedEntity {key: row.source_key})
MATCH (target:CuratedEntity {key: row.target_key})
MERGE (source)-[rel:CURATED_PUBMED_RELATION {edge_id: row.edge_id}]->(target)
SET rel.predicate = row.predicate,
    rel.graph_tier = row.graph_tier,
    rel.graph_weight = toFloat(row.graph_weight),
    rel.pmid_count = toInteger(row.pmid_count),
    rel.mention_count = toInteger(row.mention_count),
    rel.mean_confidence = toFloat(row.mean_confidence),
    rel.max_confidence = toFloat(row.max_confidence),
    rel.qc_score = toInteger(row.qc_score),
    rel.recommended_action = row.recommended_action,
    rel.decision_reasons = row.decision_reasons,
    rel.source_corpus = row.source_corpus,
    rel.evidence_sentences = row.evidence_sentences;
