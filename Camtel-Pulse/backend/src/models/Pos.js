// Pos = POS du volet financier. La table physique `pos` est PARTAGEE
// avec POSTrack (base commune) : `name`/`address`/`status` remplacent
// `nom`/`adresse`/`statut`, et les colonnes NOT NULL cote POSTrack
// (partner_id, code_pos, type_pos, stock_*, dates) sont alimentees par
// des hooks pour que Camtel puisse creer un POS sans les connaitre.
// `statut` est stocke dans la colonne canonique `status` avec les
// valeurs POSTrack (ACTIF/SUSPENDU/FERME) ; les accesseurs restaurent
// le domaine Camtel (actif/suspendu/inactif) pour le frontend.
const crypto = require('crypto');

const STATUT_TO_STATUS = {
  actif: 'ACTIF',
  suspendu: 'SUSPENDU',
  inactif: 'FERME',
  ferme: 'FERME'
};
const STATUS_TO_STATUT = {
  ACTIF: 'actif',
  SUSPENDU: 'suspendu',
  FERME: 'inactif'
};

module.exports = (sequelize, DataTypes) => {
  const Pos = sequelize.define('Pos', {
    id: {
      type: DataTypes.INTEGER,
      primaryKey: true,
      autoIncrement: true
    },
    dsm_id: {
      type: DataTypes.INTEGER,
      allowNull: false,
      references: { model: 'dsm', key: 'id' }
    },
    partner_id: {
      type: DataTypes.INTEGER,
      allowNull: true
    },
    zone_id: {
      type: DataTypes.STRING(36),
      allowNull: true,
      references: { model: 'zone', key: 'id' }
    },
    nom: {
      type: DataTypes.STRING(150),
      allowNull: false,
      field: 'name'
    },
    numero_telephone: {
      type: DataTypes.STRING(20),
      allowNull: true,
      unique: true
    },
    code_pos: {
      type: DataTypes.STRING(50),
      allowNull: false
    },
    code_dsm: {
      type: DataTypes.STRING(50),
      allowNull: true
    },
    code_zone: {
      type: DataTypes.STRING(50),
      allowNull: true
    },
    nom_reseau: {
      type: DataTypes.VIRTUAL,
      get() {
        const numero = this.getDataValue('numero_telephone');
        const codePos = this.getDataValue('code_pos');
        const codeDsm = this.getDataValue('code_dsm');
        const codeZone = this.getDataValue('code_zone');
        const code = codePos && codeDsm && codeZone ? `${codePos}_${codeDsm}_${codeZone}` : '';
        return numero && code ? `${numero} - ${code}` : this.getDataValue('nom');
      }
    },
    raison_sociale: {
      type: DataTypes.STRING(150),
      allowNull: true
    },
    adresse: {
      type: DataTypes.STRING(255),
      allowNull: true,
      field: 'address'
    },
    contact: {
      type: DataTypes.STRING(50),
      allowNull: true
    },
    statut: {
      type: DataTypes.STRING(50),
      allowNull: false,
      defaultValue: 'actif',
      field: 'status',
      get() {
        const v = this.getDataValue('statut');
        return v ? (STATUS_TO_STATUT[v] || String(v).toLowerCase()) : v;
      },
      set(value) {
        if (value == null) {
          this.setDataValue('statut', value);
          return;
        }
        const key = String(value).toLowerCase();
        this.setDataValue('statut', STATUT_TO_STATUS[key] || String(value).toUpperCase());
      }
    },
    date_adhesion: {
      type: DataTypes.DATEONLY,
      allowNull: true
    },
    // Colonnes NOT NULL cote POSTrack, remplies automatiquement.
    type_pos: {
      type: DataTypes.STRING(9),
      allowNull: false,
      defaultValue: 'NOUVEAU'
    },
    stock_initial: {
      type: DataTypes.INTEGER,
      allowNull: false,
      defaultValue: 0
    },
    stock_actuel: {
      type: DataTypes.INTEGER,
      allowNull: false,
      defaultValue: 0
    },
    date_creation: {
      type: DataTypes.DATEONLY,
      allowNull: false,
      defaultValue: DataTypes.NOW
    },
    date_expiration: {
      type: DataTypes.DATEONLY,
      allowNull: true
    }
  }, {
    tableName: 'pos',
    underscored: true,
    timestamps: true
  });

  Pos.beforeValidate(async (pos) => {
    if (pos.partner_id == null && pos.dsm_id != null) {
      const dsm = await pos.sequelize.models.Dsm.findByPk(pos.dsm_id, { attributes: ['da_id'] });
      if (dsm) pos.partner_id = dsm.da_id;
    }
    if (!pos.code_pos) {
      pos.code_pos = `POS-${crypto.randomBytes(4).toString('hex').toUpperCase()}`.slice(0, 50);
    }
    if (!pos.date_expiration) {
      const base = pos.date_creation ? new Date(pos.date_creation) : new Date();
      base.setFullYear(base.getFullYear() + 1);
      pos.date_expiration = base;
    }
  });

  Pos.associate = function associate(models) {
    Pos.belongsTo(models.Dsm, { foreignKey: 'dsm_id', as: 'dsm' });
    Pos.belongsTo(models.Zone, { foreignKey: 'zone_id', as: 'zone' });
    Pos.hasMany(models.VenteDsmAuPos, { foreignKey: 'pos_id', as: 'achats' });
    Pos.hasMany(models.Stock, { foreignKey: 'pos_id', as: 'stocks' });
  };

  return Pos;
};
