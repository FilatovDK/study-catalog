Vagrant.configure("2") do |config|
  config.vm.box = "ubuntu/jammy64"
  config.vm.hostname = "study-catalog-lab10-firewall"
  config.vm.network "private_network", ip: "192.168.56.50"

  config.vm.provider "virtualbox" do |vb|
    vb.name = "study-catalog-lab10-firewall"
    vb.memory = 1024
    vb.cpus = 1
  end

  config.vm.provision "shell", inline: "bash /vagrant/deploy-ubuntu.sh local"
  config.vm.provision "shell", inline: "bash /vagrant/configure-firewall.sh"
end
