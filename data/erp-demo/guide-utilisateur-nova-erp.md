# Guide utilisateur NovaERP (démo fictive)

Ce guide est un exemple fictif créé pour la démonstration de l'assistant. NovaERP n'est pas un vrai logiciel : la structure imite celle d'un guide utilisateur d'ERP (achats, stocks, ventes, facturation).

## 1. Connexion et mot de passe

Pour se connecter à NovaERP, saisir son identifiant (matricule à 6 chiffres) et son mot de passe sur la page d'accueil, puis choisir la société et l'établissement de travail.

Le mot de passe expire tous les 90 jours. Il doit contenir au moins 12 caractères, dont une majuscule, un chiffre et un caractère spécial.

Après 5 tentatives de connexion échouées, le compte est bloqué pendant 30 minutes. Pour un déblocage immédiat ou un mot de passe oublié, ouvrir un ticket au support informatique via le portail Helpdesk, catégorie « Accès ERP ».

## 2. Navigation et programmes

Chaque écran de NovaERP est identifié par un code programme de trois lettres et trois chiffres, par exemple ACH100 pour les commandes fournisseurs. Le code se saisit dans la barre de recherche en haut de l'écran.

Les favoris se gèrent avec le bouton étoile : un programme ajouté aux favoris apparaît dans le menu de gauche.

## 3. Créer une commande fournisseur (ACH100)

Pour créer une commande fournisseur, ouvrir le programme ACH100 puis cliquer sur « Nouvelle commande ».

1. Saisir le code fournisseur ; l'adresse et les conditions de paiement sont reprises automatiquement de la fiche fournisseur.
2. Ajouter les lignes : code article, quantité, date de livraison souhaitée. Le prix est proposé à partir du contrat fournisseur en vigueur.
3. Vérifier le total puis cliquer sur « Valider ».

Une commande dont le montant dépasse 50 000 MAD doit être approuvée par le responsable achats avant d'être envoyée au fournisseur. Son statut reste « En attente d'approbation » tant que l'approbation n'est pas donnée.

Une commande peut être modifiée tant qu'elle n'a pas été réceptionnée. Pour l'annuler, utiliser l'action « Annuler la commande » et indiquer un motif d'annulation obligatoire.

## 4. Réception des marchandises (STK200)

La réception se fait dans le programme STK200. Saisir le numéro de commande, contrôler les quantités livrées puis valider la réception. Le stock est mis à jour immédiatement.

Si la quantité livrée est différente de la quantité commandée, saisir la quantité réellement reçue et cocher « Reliquat attendu » si le fournisseur doit livrer le reste plus tard.

Les articles soumis au contrôle qualité arrivent dans l'emplacement QUARANTAINE et ne sont disponibles qu'après validation du laboratoire.

## 5. Consulter et ajuster le stock (STK100)

Le programme STK100 affiche le stock d'un article par dépôt : stock physique, stock réservé et stock disponible. Le stock disponible est égal au stock physique moins les quantités réservées par les commandes clients.

Un ajustement de stock (casse, perte, erreur d'inventaire) se fait avec l'action « Ajustement » et nécessite un code motif. Les ajustements supérieurs à 100 unités sont soumis à la validation du chef de dépôt.

L'inventaire tournant est réalisé chaque mois ; pendant l'inventaire d'un emplacement, les mouvements de stock sur cet emplacement sont bloqués.

## 6. Commandes clients et livraisons (VTE100)

Les commandes clients se créent dans VTE100. Le système vérifie automatiquement l'encours du client : si la limite de crédit est dépassée, la commande est bloquée et doit être débloquée par le service crédit.

Une fois la commande préparée, le bon de livraison est édité depuis l'action « Expédier ». Le numéro du bon de livraison est repris sur la facture.

## 7. Facturation (FAC100)

Les factures clients sont générées automatiquement chaque nuit à partir des livraisons validées dans la journée. Une facture peut aussi être générée manuellement avec l'action « Facturer maintenant » dans FAC100.

Une facture validée ne peut pas être supprimée : pour corriger une erreur, il faut créer un avoir depuis l'action « Créer un avoir », en indiquant la facture d'origine.

## 8. Rapports et exports

Tous les écrans de liste peuvent être exportés vers Excel avec le bouton « Exporter ». Les exports sont limités à 10 000 lignes ; au-delà, utiliser les rapports planifiés du programme RAP100, qui envoient le fichier par e-mail.

## 9. Messages d'erreur fréquents

- « Article bloqué » : l'article est en cours de création ou désactivé ; contacter l'administrateur des données articles.
- « Période comptable fermée » : la date saisie appartient à une période clôturée ; utiliser une date de la période ouverte ou contacter la comptabilité.
- « Encours client dépassé » : la limite de crédit du client est atteinte ; la commande doit être débloquée par le service crédit.
- « Verrouillage d'enregistrement » : un autre utilisateur modifie le même enregistrement ; attendre quelques minutes puis réessayer.

## 10. Support

Pour toute question non couverte par ce guide, ouvrir un ticket sur le portail Helpdesk. Le support ERP est disponible du lundi au vendredi, de 8h30 à 17h30.
