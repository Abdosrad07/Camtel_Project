// Dsm = DSM du volet financier. La table physique `dsm` est PARTAGEE
// avec POSTrack (base commune) : `partner_id` remplace l'ancien `da_id`,
// `full_name` remplace `nom`, et `matricule` (requis par POSTrack) est
// genere automatiquement quand Camtel cree un DSM.
const crypto = require('crypto');

module.exports = (sequelize, DataTypes) => {
  const Dsm = sequelize.define('Dsm', {
    id: {
      type: DataTypes.INTEGER,
      primaryKey: true,
      autoIncrement: true
    },
    da_id: {
      type: DataTypes.INTEGER,
      allowNull: false,
      field: 'partner_id'
    },
    zone_id: {
      type: DataTypes.STRING(36),
      allowNull: true,
      references: { model: 'zone', key: 'id' }
    },
    nom: {
      type: DataTypes.STRING(150),
      allowNull: false,
      field: 'full_name'
    },
    matricule: {
      type: DataTypes.STRING(50),
      allowNull: false
    },
    numero_telephone: {
      type: DataTypes.STRING(20),
      allowNull: true,
      unique: true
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
        const codeDsm = this.getDataValue('code_dsm');
        const codeZone = this.getDataValue('code_zone');
        const code = codeDsm && codeZone ? `${codeDsm}_${codeZone}` : '';
        return numero && code ? `${numero} - ${code}` : this.getDataValue('nom');
      }
    },
    raison_sociale: {
      type: DataTypes.STRING(150),
      allowNull: true
    },
    adresse: {
      type: DataTypes.STRING(255),
      allowNull: true
    },
    contact: {
      type: DataTypes.STRING(50),
      allowNull: true
    },
    statut: {
      type: DataTypes.STRING(50),
      allowNull: false,
      defaultValue: 'actif'
    },
    date_adhesion: {
      type: DataTypes.DATEONLY,
      allowNull: true
    }
  }, {
    tableName: 'dsm',
    underscored: true,
    timestamps: true
  });

  // POSTrack exige un matricule unique sur chaque DSM ; Camtel ne le
  // saisit pas, on en genere un stable a partir du code reseau.
  Dsm.beforeValidate(async (dsm) => {
    if (!dsm.matricule) {
      const base = dsm.code_dsm || `DSM-${dsm.da_id || 'X'}`;
      dsm.matricule = `${base}-${crypto.randomBytes(3).toString('hex').toUpperCase()}`.slice(0, 50);
    }
  });

  Dsm.associate = function associate(models) {
    Dsm.belongsTo(models.Da, { foreignKey: 'da_id', as: 'da' });
    Dsm.belongsTo(models.Zone, { foreignKey: 'zone_id', as: 'zone' });
    Dsm.hasMany(models.Pos, { foreignKey: 'dsm_id', as: 'pos_list' });
    Dsm.hasMany(models.VenteDsmAuPos, { foreignKey: 'dsm_id', as: 'ventes' });
    Dsm.hasMany(models.Stock, { foreignKey: 'dsm_id', as: 'stocks' });
  };

  return Dsm;
};
