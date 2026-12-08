# Welcome
This repository is meant as a lab to test [streaming lidar](https://github.com/M3S-Kuura/lidar-streaming). To use much of it you need [ansible](https://docs.ansible.com/projects/ansible/latest/installation_guide/intro_installation.html).
The VMs used in the lab were originally run inside PVE but any other virtualization should work.

## Usage 

1. Create .env
```
ANSIBLE_BECOME_PASS=<change-this-to-vm-pass>
```
I used the same password for all virtual machines if you need more security change the source code.

2. Run setup scripts on the machines
```bash
set -a && source .env && set +a
ansible-playbook playbook.yml -i inventory.yml
```
Everything is hardcoded as of now so you may need to create separate inventory for yourself.

3. Use scripts
```bash
./scripts/<script>
```
The scripts all have their specific purpose but the main scipt is run-all-profiles which runs tests against all the defined network configurations.

## Notes
- The VMs partitions etc can be set in the ubuntu installation menu. Another network interface needs to be manually added.
- To get the become module of ansible to work with sudo there was a change: sudo update-alternatives --set sudo /usr/bin/sudo.ws. This was because the sudo-rs doesn't work with the ansible-core I've as of now but fix was coming.


