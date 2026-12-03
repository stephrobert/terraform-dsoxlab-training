# Réparer un apply échoué et livrer une première infra

Challenge du module **Premières infras**. Il reprend les gestes du module sur
une vraie machine KVM : réseau virtuel, VM libvirt, variables, inventaire
Ansible produit par Terraform, et reprise après un apply qui a échoué. Six
contrôles, seuil 70, aucun indice.

| | |
|---|---|
| Poste | Terraform 1.17 et libvirt (`qemu:///system`), comme pour les labs du module ; `ansible-playbook` sur le PATH |
| Ressources | une VM de 768 Mio et un réseau isolé, préfixés au hasard |
| Durée | environ 45 minutes |
| Page associée | [Challenge : réparer et livrer une première infra](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/reparer-et-livrer-une-premiere-infra/#mettre-en-pratique) |

`dsoxlab run` prépare le terrain : il télécharge l'image Ubuntu 24.04 la
première fois (empreinte vérifiée), puis rejoue l'apply de la collègue, qui
échoue. `dsoxlab clean` retire tout ce qui porte le préfixe du challenge.

```bash
dsoxlab run    tf-challenge-reparer-et-livrer-une-premiere-infra
dsoxlab check  tf-challenge-reparer-et-livrer-une-premiere-infra
dsoxlab submit tf-challenge-reparer-et-livrer-une-premiere-infra
dsoxlab clean  tf-challenge-reparer-et-livrer-une-premiere-infra
```

L'énoncé est dans `dsoxlab challenge`.
