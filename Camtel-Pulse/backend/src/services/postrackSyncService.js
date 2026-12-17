// Synchronisation des comptes Camtel-Pulse vers POSTrack (`users`).
// La base SQLite est partagee : les ecritures `utilisateur` sont
// repercutees dans `users` en best-effort. Le hash bcrypt est compatible
// dans les deux sens et partner_id/dsm_id pointent sur les tables
// partagees `partners`/`dsm`.
const db = require('../models');
const { QueryTypes } = require('sequelize');

const ROLE_MAP = [
  [/admin|super/i, 'ADMIN'],
  [/manager/i, 'MANAGER'],
  [/chef/i, 'CHEF_OPERATIONNEL'],
];

function mapRole(libelle) {
  const l = String(libelle || '');
  for (const [re, role] of ROLE_MAP) if (re.test(l)) return role;
  return 'OPERATIONNEL';
}

function toInt(v) {
  const n = parseInt(v, 10);
  return Number.isFinite(n) ? n : null;
}

async function roleLibelle(roleId) {
  if (!roleId) return '';
  const role = await db.Role.findByPk(roleId);
  return (role && role.libelle) || '';
}

async function syncUserToPostrack(user) {
  try {
    const u = typeof user.toJSON === 'function' ? user.toJSON() : user;
    const email = u.email;
    if (!email) return;
    const libelle = u.role_libelle || (u.role && u.role.libelle) || (await roleLibelle(u.role_id));
    const role = mapRole(libelle);
    const partnerId = toInt(u.da_id);
    const dsmId = toInt(u.dsm_id);
    const isActive = u.statut === 'actif' ? 1 : 0;
    const now = new Date().toISOString().slice(0, 19).replace('T', ' ');

    const existing = await db.sequelize.query(
      'SELECT id FROM users WHERE lower(email)=lower(:email) LIMIT 1',
      { replacements: { email }, type: QueryTypes.SELECT }
    );
    if (existing.length) {
      await db.sequelize.query(
        `UPDATE users SET is_active=:isActive, role=:role,
           partner_id=COALESCE(:partnerId, partner_id),
           dsm_id=COALESCE(:dsmId, dsm_id),
           hashed_password=:pwd
         WHERE lower(email)=lower(:email)`,
        { replacements: { isActive, role, partnerId, dsmId, pwd: u.mot_de_passe, email } }
      );
      return;
    }
    await db.sequelize.query(
      `INSERT INTO users
         (username, email, hashed_password, full_name, role, is_active,
          partner_id, dsm_id, created_at)
       VALUES (:username,:email,:pwd,:fullName,:role,:isActive,:partnerId,:dsmId,:now)`,
      {
        replacements: {
          username: String(u.matricule || email).slice(0, 80),
          email,
          pwd: u.mot_de_passe,
          fullName: u.nom_complet || u.matricule || email,
          role,
          isActive,
          partnerId,
          dsmId,
          now,
        },
      }
    );
  } catch (error) {
    // La synchro ne doit jamais faire echouer l'operation principale.
    console.warn('[postrack-sync] utilisateur -> users:', error.message);
  }
}

module.exports = { syncUserToPostrack };
