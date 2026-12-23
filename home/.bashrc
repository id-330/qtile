#
# ~/.bashrc
#

# If not running interactively, don't do anything
[[ $- != *i* ]] && return

alias ls='ls --color=auto'
alias grep='grep --color=auto'
PS1='[\u@\h \W]❯ '

# Prompt monochrome
[ -f /usr/share/git/completion/git-prompt.sh ] && . /usr/share/git/completion/git-prompt.sh
command -v __git_ps1 >/dev/null || __git_ps1() { :; }

PS1='\[\e[38;5;245m\]\u@\h:\w$(__git_ps1 " [%s]")\n\[\e[38;5;255m\]❯ \[\e[0m\]'
source ~/.local/share/blesh/ble.sh
export PATH="$HOME/.local/bin:$PATH"
