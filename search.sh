
for n in kribble krible kriblesp cribblesp criblesp kreuset veristone crivarium crivoluz crivoespirita lucidstone; do
  com=$(curl -sL --max-time 8 -o /dev/null -w "%{http_code}" "https://rdap.verisign.com/com/v1/domain/${n}.com")
  appcom=$(curl -sL --max-time 8 -o /dev/null -w "%{http_code}" "https://rdap.verisign.com/com/v1/domain/${n}app.com")
  br=$(curl -sL --max-time 8 -o /dev/null -w "%{http_code}" "https://rdap.registro.br/domain/${n}.com.br")
  gh=$(curl -sL --max-time 8 -o /dev/null -w "%{http_code}" "https://github.com/${n}")
  printf "%-8s | .com:%s | app.com:%s | .com.br:%s | gh:%s\n" "$n" "$com" "$appcom" "$br" "$gh"
  sleep 2
done
