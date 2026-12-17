// Da = partenaire du volet financier. La table physique est `partners`,
// PARTAGEE avec POSTrack (base commune camtel_shared.db) : les colonnes
// portent a la fois le referentiel finance (Camtel fait foi pour
// l'identite) et les donnees techniques POSTrack (responsable, zones,
// perimetre...). Les ids sont des INTEGER auto-increment (convention
// POSTrack) ; les UUID historiques ont ete remappes par la migration
// tools/migrate_to_shared_db.py.
module.exports = (sequelize, DataTypes) => {
    const Da = sequelize.define('Da', {
        id: {
            type: DataTypes.INTEGER,
            primaryKey: true,
            autoIncrement: true
        },
        centre_id: {
            type: DataTypes.STRING(36),
            allowNull: true,
            references: {
                model: 'centre',
                key: 'id'
            }
        },
        code: {
            type: DataTypes.STRING(50),
            allowNull: false,
            unique: true
        },
        nom: {
            type: DataTypes.STRING(150),
            allowNull: false,
            field: 'name'
        },
        region: {
            type: DataTypes.STRING(100),
            allowNull: true
        },
        numero_sim: {
            type: DataTypes.STRING(50),
            allowNull: true,
            field: 'master_sim_number'
        },
        code_zone: {
            type: DataTypes.STRING(50),
            allowNull: true
        },
        nom_reseau: {
            type: DataTypes.VIRTUAL,
            get() {
                const numero = this.getDataValue('numero_sim');
                const code = this.getDataValue('code');
                return numero && code ? `${numero} - ${code}` : this.getDataValue('nom');
            }
        },
        objectif_mensuel: {
            type: DataTypes.DECIMAL(15, 2),
            allowNull: false,
            defaultValue: 0
        },
        active: {
            type: DataTypes.BOOLEAN,
            allowNull: false,
            defaultValue: true,
            field: 'is_active'
        }
    }, {
        tableName: 'partners',
        underscored: true,
        timestamps: true
    });

    Da.associate = function associate(models) {
        Da.belongsTo(models.Centre, { foreignKey: 'centre_id', as: 'centre' });
        Da.hasMany(models.Dsm, { foreignKey: 'da_id', as: 'dsms' });
        Da.hasMany(models.Utilisateur, { foreignKey: 'da_id', as: 'utilisateurs' });
        Da.hasMany(models.AffectationOperationnelPartenaire, {
            foreignKey: 'da_id',
            as: 'affectationsOperationnels'
        });
    };

    return Da;
};
