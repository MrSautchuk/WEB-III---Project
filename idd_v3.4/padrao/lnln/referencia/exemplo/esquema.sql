-- Copyright (c) 2026 Oscar Neris (https://github.com/osnrjr)
-- SPDX-License-Identifier: MIT
-- Exemplo didático em SQLite: três identificadores, cada um no seu lugar (especificação, seção 1.4).
CREATE TABLE pedido (
  id INTEGER PRIMARY KEY,                     -- sequencial: nunca sai do banco
  uuid TEXT NOT NULL UNIQUE,                  -- UUID v4: rotas, links e APIs
  id_interno TEXT NOT NULL UNIQUE CHECK (     -- LNLN: telas, recibos e busca
    id_interno GLOB '[A-Z][1-9][A-Z][1-9][A-Z][1-9][A-Z][1-9][A-Z][1-9][A-Z][1-9][A-Z][1-9][A-Z][1-9]'
    AND substr(id_interno, 1, 2) = 'Q9'         -- tipo: recomendado, não obrigatório
    AND substr(id_interno, 3, 2) <> 'Z9'
    AND (46 * unicode(substr(id_interno, 1, 1)) + 63 * unicode(substr(id_interno, 2, 1)) + 224 * unicode(substr(id_interno, 3, 1)) + 232 * unicode(substr(id_interno, 4, 1))
         + 167 * unicode(substr(id_interno, 5, 1)) + 195 * unicode(substr(id_interno, 6, 1)) + 57 * unicode(substr(id_interno, 7, 1)) + 178 * unicode(substr(id_interno, 8, 1))
         + 204 * unicode(substr(id_interno, 9, 1)) + 198 * unicode(substr(id_interno, 10, 1)) + 104 * unicode(substr(id_interno, 11, 1)) + 17 * unicode(substr(id_interno, 12, 1))
         + 225 * unicode(substr(id_interno, 13, 1)) + 218 * unicode(substr(id_interno, 14, 1)) + 118 * unicode(substr(id_interno, 15, 1)) + 202 * unicode(substr(id_interno, 16, 1)) + 25) % 233 = 0
  ),
  dono TEXT NOT NULL,
  descricao TEXT NOT NULL
);

-- O que a especificação manda registrar (seção 10.5). Num sistema real, some em contadores por período: uma linha por
-- tentativa encheria o banco durante um ataque.
CREATE TABLE evento (
  quando REAL NOT NULL,                       -- segundos desde 1970
  usuario TEXT NOT NULL,
  origem TEXT NOT NULL,
  rota TEXT NOT NULL,
  evento TEXT NOT NULL                        -- VERIFICADOR_INVALIDO, INEXISTENTE, SEM_PERMISSAO...
);
