// Neo4j import script for ESRD PubMed knowledge graph
// Put these files in Neo4j's import directory before running:
//   07_pubmed_graph_nodes_esrd.csv
//   07_pubmed_graph_edges_esrd.csv

CREATE CONSTRAINT entity_key IF NOT EXISTS
FOR (e:Entity) REQUIRE e.key IS UNIQUE;

LOAD CSV WITH HEADERS FROM 'file:///07_pubmed_graph_nodes_esrd.csv' AS row
MERGE (e:Entity {key: row.entity_key})
SET e.node_id = row.node_id,
    e.name = row.entity_name,
    e.type = row.entity_type,
    e.degree = toInteger(row.degree),
    e.weighted_degree = toFloat(row.weighted_degree),
    e.core_edge_count = toInteger(row.core_edge_count),
    e.supporting_edge_count = toInteger(row.supporting_edge_count);

LOAD CSV WITH HEADERS FROM 'file:///07_pubmed_graph_edges_esrd.csv' AS row
MATCH (source:Entity {key: row.source_key})
MATCH (target:Entity {key: row.target_key})
MERGE (source)-[rel:PUBMED_RELATION {edge_id: row.edge_id}]->(target)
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

CREATE INDEX entity_name IF NOT EXISTS
FOR (e:Entity) ON (e.name);

CREATE INDEX entity_type IF NOT EXISTS
FOR (e:Entity) ON (e.type);

CREATE INDEX relation_predicate IF NOT EXISTS
FOR ()-[rel:PUBMED_RELATION]-() ON (rel.predicate);

CREATE INDEX relation_tier IF NOT EXISTS
FOR ()-[rel:PUBMED_RELATION]-() ON (rel.graph_tier);

// Example queries:
// MATCH (e:Entity)-[r:PUBMED_RELATION]->(o:Entity)
// WHERE e.name = 'end-stage renal disease' AND r.graph_tier = 'core'
// RETURN e, r, o
// ORDER BY r.graph_weight DESC
// LIMIT 50;
//
// MATCH path = (e:Entity {name:'end-stage renal disease'})-[r:PUBMED_RELATION*1..2]-(o:Entity)
// RETURN path
// LIMIT 100;
