# Notes
- The VMs partitions etc can be set in the ubuntu installation menu. Another network interface needs to be manually added.
- To get the become module of ansible to work with sudo there was a change: sudo update-alternatives --set sudo /usr/bin/sudo.ws. This was because the sudo-rs doesn't work with the ansible-core I've as of now but fix was coming.

## Workflow
 1. Setup network conditions manually by using the tc command.
 2. Start the lab run which will collect all the necessary metrics.
 3. Collect everything and reset.
 4. Repeat
