-- Parte 2b: tabla del recortador de URLs
CREATE TABLE IF NOT EXISTS urls (codigo VARCHAR(20) PRIMARY KEY, url VARCHAR(2048) NOT NULL);
INSERT IGNORE INTO urls VALUES ('Git1','https://opensource.com/article/22/9/git-configuration-linux');
INSERT IGNORE INTO urls VALUES ('Flask1','https://realpython.com/flask-connexion-rest-api/');
INSERT IGNORE INTO urls VALUES ('Flask2','https://blog.logrocket.com/creating-python-rest-apis-flask-connexion-sqlalchemy/');
