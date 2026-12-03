# Challenge : réparer un apply échoué et livrer une première infra

## La situation

Une collègue préparait la machine de l'atelier sur l'hôte libvirt du poste.
Son `terraform apply` a échoué au milieu, puis elle a été appelée ailleurs.
Le répertoire de travail est resté tel quel : sa configuration, le state
qu'elle a laissé, ses entrées dans `entrees.auto.tfvars.json`, la clé du
compte `deploiement` dans `acces/`, et le playbook de l'atelier, `temoin.yml`.

Lancez `terraform plan` et lisez le state avant de toucher à quoi que ce
soit : une partie de l'infrastructure existe déjà, une autre non.

## Le cahier des charges

1. Le réseau `<prefixe>-reseau` est **isolé** : il ne fait sortir aucun
   trafic de l'hôte. Il est actif et distribue en DHCP la plage des entrées.
2. La machine `<prefixe>-vm` **tourne**, raccordée à ce réseau et à lui seul,
   avec **768 Mio** de mémoire. Cette valeur vient d'une variable, réglée dans
   un fichier de valeurs chargé automatiquement.
3. Le provider `dmacvicar/libvirt` reste en **0.9.9**, et sa contrainte de
   version refuse toute autre série que 0.9 : une 0.8 comme une 0.10.
4. Le volume de brouillon de la collègue **disparaît**, de l'hôte comme du
   state.
5. Terraform **écrit l'inventaire** Ansible `inventaire.ini`, par une
   ressource de sa configuration. Il porte l'adresse que le DHCP a réellement
   donnée à la machine, avec le compte `deploiement` et la clé
   `acces/id_ed25519`, dans le groupe `atelier`.
6. Le playbook `temoin.yml`, que vous ne modifiez pas, a été **joué** sur la
   machine avec cet inventaire.
7. Une fois tout livré, un **second plan n'annonce plus rien**, et rien de ce
   qui porte le préfixe n'existe sur l'hôte en dehors du state.

Ne modifiez pas `entrees.auto.tfvars.json` : le correcteur s'appuie sur ses
valeurs.

## Comment vous serez noté

Le challenge est noté sur l'état final, jamais sur les commandes tapées : ce
que `virsh` voit sur l'hôte, le state, le plan, le lock file, et le contenu de
la machine. Les **six contrôles pèsent autant**. Le seuil est de **70 sur
100**.

Aucun indice n'est proposé : les leçons du module ont tout enseigné.

```bash
dsoxlab check  tf-challenge-reparer-et-livrer-une-premiere-infra
dsoxlab submit tf-challenge-reparer-et-livrer-une-premiere-infra
```
