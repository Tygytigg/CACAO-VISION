-- Schema PostgreSQL CACAO-VISION (genere par scripts/export_schema.py)

CREATE TABLE lots (
	id SERIAL NOT NULL, 
	code VARCHAR(32) NOT NULL, 
	origine VARCHAR(120) NOT NULL, 
	cooperative VARCHAR(120) NOT NULL, 
	poids_kg FLOAT, 
	humidite_pct FLOAT, 
	date_reception DATE NOT NULL, 
	source VARCHAR(10) NOT NULL, 
	notes TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_lots_code ON lots (code);

CREATE TABLE analyses (
	id SERIAL NOT NULL, 
	lot_id INTEGER NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	station_id VARCHAR(40) NOT NULL, 
	n_feves INTEGER NOT NULL, 
	n_normales INTEGER NOT NULL, 
	n_moisies INTEGER NOT NULL, 
	n_ardoisees INTEGER NOT NULL, 
	n_cassees INTEGER NOT NULL, 
	n_incertaines INTEGER NOT NULL, 
	n_etrangeres INTEGER NOT NULL, 
	modele_version VARCHAR(40) NOT NULL, 
	image_path VARCHAR(255), 
	statut VARCHAR(12) NOT NULL, 
	grade_propose VARCHAR(60) NOT NULL, 
	raisons TEXT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(lot_id) REFERENCES lots (id)
);

CREATE INDEX ix_analyses_lot_id ON analyses (lot_id);

CREATE TABLE evenements (
	id SERIAL NOT NULL, 
	lot_id INTEGER NOT NULL, 
	type VARCHAR(30) NOT NULL, 
	acteur VARCHAR(80) NOT NULL, 
	detail TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(lot_id) REFERENCES lots (id)
);

CREATE INDEX ix_evenements_lot_id ON evenements (lot_id);

CREATE TABLE validations (
	id SERIAL NOT NULL, 
	analyse_id INTEGER NOT NULL, 
	valideur VARCHAR(80) NOT NULL, 
	decision VARCHAR(10) NOT NULL, 
	n_normales INTEGER NOT NULL, 
	n_moisies INTEGER NOT NULL, 
	n_ardoisees INTEGER NOT NULL, 
	n_cassees INTEGER NOT NULL, 
	n_incertaines INTEGER NOT NULL, 
	grade_final VARCHAR(60) NOT NULL, 
	commentaire TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(analyse_id) REFERENCES analyses (id)
);

CREATE INDEX ix_validations_analyse_id ON validations (analyse_id);
