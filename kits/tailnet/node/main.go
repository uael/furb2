//go:build ts_omit_peerapiserver && ts_omit_logtail

// node: a machine of its own in the tailnet of a person, which lets his devices and guests in to furb, and carries this machine to his others.
//
//	node serve HOME          serve until it is stopped. HOME is the folder of furb, whose folder tailnet holds all that the node keeps
//	node dial HOME MACHINE   carry stdin and stdout to that machine
//	node ask HOME JSON       ask the node that serves, and print its answer
//
// A stream from another machine begins with one line of JSON, and Tailscale names who comes: no word of his does.
//
//	{"sessions": true}          what `furb sessions --json --watch` prints
//	{"sessions": [word, ..]}    what `furb sessions` says to these words, such as new
//	{"machines": true}          the other machines of the owner that run a node
//	{"to": name}                the unix socket HOME/tailnet/to/NAME, which a program of the owner put there, behind one line that says who comes
//	any other                   goes to `furb socket`, with all that follows
//
// The device of the login of this node is its owner. Another login needs a name in guests.json and is that guest, for `furb socket` alone. A tagged device is nobody.
//
// The socket HOME/tailnet/socket opens to the account of the machine alone. It takes one line: {"status": true}, {"dial": machine}, {"end": device},
// {"let": device}, {"login": true}, which gives the status a page for a new sign-in while the old one still serves, or {"logout": true}.
//
// The file tags names what is left out of Tailscale. Two of these are no choice, so nothing builds without them: the server of its own API, which on a Mac listens
// on each network card, and the program that sends its log to Tailscale.
package main

import (
	"bufio"
	"cmp"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"sync"
	"syscall"
	"time"

	"github.com/skip2/go-qrcode"
	"tailscale.com/client/local"
	"tailscale.com/client/tailscale/apitype"
	"tailscale.com/envknob"
	"tailscale.com/ipn/ipnstate"
	"tailscale.com/tsnet"
)

const (
	port   = 7433
	prefix = "furb-" // each node of furb has the name of its machine behind this
	most   = 1 << 16 // bytes of a first line
	wait   = 10 * time.Second
)

// device is one that came in, by the id that Tailscale gives it, which no new name changes.
type device struct {
	Name  string    `json:"name"`
	OS    string    `json:"os"`
	Login string    `json:"login"`
	First time.Time `json:"first"`
	Last  time.Time `json:"last"`
	Ended bool      `json:"ended"`
}

type node struct {
	home, at string
	ts       *tsnet.Server
	lc       *local.Client
	mu       sync.Mutex
	devices  map[string]*device
	links    map[string]map[net.Conn]func() // the open streams of each device, each with what ends it
}

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func run(words []string) error {
	switch {
	case len(words) == 2 && words[0] == "serve":
		return serve(words[1])
	case len(words) == 3 && words[0] == "dial":
		return carry(words[1], map[string]any{"dial": words[2]})
	case len(words) == 3 && words[0] == "ask":
		var asked map[string]any
		if err := json.Unmarshal([]byte(words[2]), &asked); err != nil {
			return err
		}
		return carry(words[1], asked)
	}
	return errors.New("node serve HOME, node dial HOME MACHINE or node ask HOME JSON")
}

// refusal is the last line of a stream. A client that gets one does not come back by itself: kind tells it what helps, as invite, ended, tag or session.
type refusal struct{ kind, why string }

func (r refusal) Error() string { return r.why }

func line(why error) []byte {
	kind := "fault"
	if r, ok := errors.AsType[refusal](why); ok {
		kind = r.kind
	}
	said, _ := json.Marshal(map[string]string{"refused": "", "kind": kind, "why": why.Error()})
	return append(said, '\n')
}

// carry says one line to the node that serves here, and then passes stdin and stdout. A refusal goes to stderr, as that of ssh does.
func carry(home string, asked map[string]any) error {
	c, err := net.Dial("unix", filepath.Join(home, "tailnet/socket"))
	if err != nil {
		return errors.New("furb is not in your tailnet on this machine: /tailnet on")
	}
	said, _ := json.Marshal(asked)
	if _, err := c.Write(append(said, '\n')); err != nil {
		return err
	}
	from := bufio.NewReader(c)
	line, err := from.ReadBytes('\n')
	if err != nil {
		return errors.New("the node of this machine ended")
	}
	var got struct{ Why string }
	if json.Unmarshal(line, &got) == nil && got.Why != "" {
		if asked["dial"] != nil {
			os.Stdout.Write(line) // a client reads it as it reads one of the other machine
		}
		return errors.New(got.Why)
	}
	if asked["dial"] == nil {
		_, err = os.Stdout.Write(line)
		return err
	}
	go func() {
		io.Copy(c, os.Stdin)
		c.(*net.UnixConn).CloseWrite()
	}()
	_, err = io.Copy(os.Stdout, from)
	return err
}

func serve(home string) error {
	at := filepath.Join(home, "tailnet")
	if err := os.MkdirAll(at, 0o700); err != nil {
		return err
	}
	if err := os.Chmod(at, 0o700); err != nil {
		return err
	}
	lock, err := os.OpenFile(filepath.Join(at, "lock"), os.O_CREATE|os.O_RDWR, 0o600)
	if err != nil {
		return err
	}
	if syscall.Flock(int(lock.Fd()), syscall.LOCK_EX|syscall.LOCK_NB) != nil {
		return errors.New("a node serves here already")
	}
	defer lock.Close()
	envknob.SetNoLogsNoSupport() // else Tailscale gets a log of this node
	name, err := os.Hostname()
	if err != nil {
		return err
	}
	name = regexp.MustCompile("[^a-z0-9-]+").ReplaceAllString(strings.ToLower(strings.TrimSuffix(name, ".local")), "-")
	quiet := func(string, ...any) {} // its log would hold the address of a sign-in
	n := &node{home: home, at: at, devices: map[string]*device{}, links: map[string]map[net.Conn]func(){}}
	n.ts = &tsnet.Server{Dir: filepath.Join(at, "state"), Hostname: prefix + cmp.Or(os.Getenv("FURB_TAILNET_NAME"), name), ControlURL: os.Getenv("FURB_TAILNET_CONTROL"), Logf: quiet, UserLogf: quiet}
	if err := n.reads("devices.json", &n.devices); err != nil {
		return err
	}
	if n.lc, err = n.ts.LocalClient(); err != nil {
		return err
	}
	defer n.ts.Close()
	far, err := n.ts.Listen("tcp", fmt.Sprintf(":%d", port))
	if err != nil {
		return err
	}
	path := filepath.Join(at, "socket")
	os.Remove(path) // the lock is held, so nobody serves it
	near, err := net.Listen("unix", path)
	if err != nil {
		return err
	}
	if err := os.Chmod(path, 0o600); err != nil {
		return err
	}
	ends := make(chan error, 3)
	go func() { ends <- accepts(far, n.comes) }()
	go func() { ends <- accepts(near, n.asked) }()
	go n.leads()
	told := make(chan os.Signal, 1)
	signal.Notify(told, syscall.SIGTERM, syscall.SIGINT)
	go func() { <-told; ends <- nil }()
	return <-ends
}

func accepts(from net.Listener, does func(net.Conn)) error {
	for {
		c, err := from.Accept()
		if err != nil {
			return err
		}
		go func() {
			defer c.Close()
			does(c)
		}()
	}
}

func (n *node) reads(name string, to any) error {
	said, err := os.ReadFile(filepath.Join(n.at, name))
	if errors.Is(err, os.ErrNotExist) {
		return nil
	}
	if err != nil {
		return err
	}
	return json.Unmarshal(said, to)
}

// keeps writes the devices, whole or not at all. The caller holds the lock.
func (n *node) keeps() error {
	said, err := json.MarshalIndent(n.devices, "", "  ")
	if err != nil {
		return err
	}
	path := filepath.Join(n.at, "devices.json")
	if err := os.WriteFile(path+".new", said, 0o600); err != nil {
		return err
	}
	return os.Rename(path+".new", path)
}

// first reads the one line with which a stream begins.
func first(c net.Conn) (*bufio.Reader, []byte, error) {
	from := bufio.NewReaderSize(c, most)
	c.SetReadDeadline(time.Now().Add(wait))
	line, err := from.ReadSlice('\n')
	c.SetReadDeadline(time.Time{})
	return from, slices.Clone(line), err
}

// guest says as whom somebody comes: "" for the owner, or why he does not.
func (n *node) guest(who *apitype.WhoIsResponse, self *ipnstate.Status) (string, error) {
	switch {
	case who.Node.IsTagged():
		return "", refusal{"tag", "a device with a tag belongs to nobody, so it opens no session"}
	case self.Self != nil && !self.Self.IsTagged() && who.UserProfile.ID == self.Self.UserID:
		return "", nil
	}
	guests := map[string]string{}
	if err := n.reads("guests.json", &guests); err != nil {
		return "", err
	}
	if name := guests[strings.ToLower(who.UserProfile.LoginName)]; name != "" {
		return name, nil
	}
	return "", refusal{"invite", "nobody invited you to a session of this machine"}
}

var ended = refusal{"ended", "this device was ended on that machine. There /tailnet lets it in again"}

// opens counts a stream of a device that may come, before a byte of it goes on.
func (n *node) opens(id string, now device, c net.Conn, over func()) error {
	n.mu.Lock()
	defer n.mu.Unlock()
	had := n.devices[id]
	if had != nil && had.Ended {
		return ended
	}
	if had != nil {
		now.First = had.First
	}
	n.devices[id] = &now
	if n.links[id] == nil {
		n.links[id] = map[net.Conn]func(){}
	}
	n.links[id][c] = over
	return n.keeps()
}

// closes ends a stream. One whose device was ended hears it, on a line of its own, since what stood before can be half a line.
func (n *node) closes(id string, c net.Conn) {
	n.mu.Lock()
	if n.devices[id].Ended {
		c.SetWriteDeadline(time.Now().Add(time.Second))
		defer c.Write(append([]byte("\n"), line(ended)...))
	}
	defer n.mu.Unlock()
	delete(n.links[id], c)
	n.devices[id].Last = time.Now()
	n.keeps()
}

// comes serves one stream of the tailnet.
func (n *node) comes(c net.Conn) {
	ctx, over := context.WithCancel(context.Background())
	defer over()
	who, err := n.lc.WhoIs(ctx, c.RemoteAddr().String())
	if err != nil {
		return
	}
	self, err := n.lc.StatusWithoutPeers(ctx)
	if err != nil {
		return
	}
	guest, err := n.guest(who, self)
	id, now := string(who.Node.StableID), time.Now()
	if err == nil {
		system := ""
		if who.Node.Hostinfo.Valid() { // a device that somebody shared can come with none
			system = who.Node.Hostinfo.OS()
		}
		err = n.opens(id, device{Name: who.Node.ComputedName, OS: system, Login: who.UserProfile.LoginName, First: now, Last: now}, c, over)
	}
	if err != nil {
		c.Write(line(err))
		return
	}
	defer n.closes(id, c)
	from, begins, err := first(c)
	if err != nil {
		return
	}
	var asked struct {
		Sessions any
		Machines bool
		To       string
	}
	json.Unmarshal(begins, &asked)
	words := []string{"socket"}
	switch {
	case (asked.Sessions != nil || asked.Machines || asked.To != "") && guest != "":
		c.Write(line(refusal{"invite", "what stands on this machine is for its owner"}))
		return
	case asked.Machines:
		if st, err := n.lc.Status(ctx); err == nil {
			json.NewEncoder(c).Encode(map[string]any{"machines": slices.DeleteFunc(n.machines(st), func(one machine) bool { return !one.Own })})
		}
		return
	case asked.To != "":
		n.hands(ctx, c, from, begins, asked.To, map[string]string{"id": id, "name": who.Node.ComputedName, "login": who.UserProfile.LoginName})
		return
	case asked.Sessions != nil:
		words = sessions(asked.Sessions)
	case guest != "":
		words = append(words, guest)
	}
	furb := exec.CommandContext(ctx, filepath.Join(n.home, "furb"), words...)
	furb.Dir = n.at
	furb.Stdout = c
	why := &strings.Builder{}
	furb.Stderr = why
	furb.WaitDelay = time.Second // what it left behind can hold its output
	to, err := furb.StdinPipe()
	if err == nil {
		err = furb.Start()
	}
	if err != nil {
		c.Write(line(fmt.Errorf("furb does not start on that machine: %w", err)))
		return
	}
	go func() {
		if asked.Sessions == nil {
			to.Write(begins)
		}
		io.Copy(to, from)
		to.Close()
	}()
	if furb.Wait() != nil && asked.Sessions != nil && why.Len() > 0 {
		c.Write(line(errors.New(strings.TrimPrefix(strings.TrimSpace(why.String()), "furb: "))))
	}
}

// sessions gives the words for `furb sessions`. A folder that begins with ~ is one of this machine, as a shell takes it.
func sessions(asked any) []string {
	words := []string{"sessions"}
	list, some := asked.([]any)
	if !some {
		return append(words, "--json", "--watch")
	}
	for n, one := range list {
		word := fmt.Sprint(one)
		if home, err := os.UserHomeDir(); err == nil && n > 0 && list[0] == "new" && (word == "~" || strings.HasPrefix(word, "~/")) {
			word = home + word[1:]
		}
		words = append(words, word)
	}
	return words
}

// hands gives a stream of the owner to the program that listens for this name.
func (n *node) hands(ctx context.Context, c net.Conn, from *bufio.Reader, begins []byte, name string, who map[string]string) {
	if !regexp.MustCompile("^[a-z0-9_-]+$").MatchString(name) {
		c.Write(line(fmt.Errorf("%q is no name of a program", name)))
		return
	}
	to, err := net.Dial("unix", filepath.Join(n.at, "to", name))
	if err != nil {
		c.Write(line(fmt.Errorf("%s does not run on that machine", name)))
		return
	}
	defer context.AfterFunc(ctx, func() { to.Close() })() // a device that is ended leaves at once
	defer to.Close()
	said, _ := json.Marshal(who)
	to.Write(append(append(said, '\n'), begins...))
	go func() {
		io.Copy(to, from)
		to.(*net.UnixConn).CloseWrite()
	}()
	io.Copy(c, to)
}

type machine struct {
	Name   string    `json:"name"` // the short one for a machine of this login, and the whole one for that of somebody else, who may have invited this person
	Own    bool      `json:"own"`
	Online bool      `json:"online"`
	Seen   time.Time `json:"seen"`
	ip     string
}

// machines are the others in sight that run a node of furb.
func (n *node) machines(st *ipnstate.Status) []machine {
	all := []machine{}
	for _, one := range st.Peer {
		name, ours := strings.CutPrefix(strings.Split(one.DNSName, ".")[0], prefix)
		if ours && one.OS != "iOS" && !one.IsTagged() && len(one.TailscaleIPs) > 0 {
			own := one.UserID == st.Self.UserID
			if !own {
				name = strings.TrimSuffix(one.DNSName, ".")
			}
			all = append(all, machine{name, own, one.Online, one.LastSeen, one.TailscaleIPs[0].String()})
		}
	}
	slices.SortFunc(all, func(a, b machine) int { return cmp.Compare(a.Name, b.Name) })
	return all
}

// leads keeps a program for each machine that this one reaches, by which furb goes there in the place of ssh.
func (n *node) leads() {
	ways, own := filepath.Join(n.home, "ways"), []string{}
	program, err := os.Executable()
	if err != nil || os.MkdirAll(ways, 0o700) != nil { // that it stands tells a window to look there
		return
	}
	for ; ; time.Sleep(5 * time.Second) {
		ctx, over := context.WithTimeout(context.Background(), wait)
		st, err := n.lc.Status(ctx)
		over()
		if err != nil || st.BackendState != "Running" {
			continue
		}
		names := []string{}
		for _, one := range n.machines(st) {
			names = append(names, one.Name)
		}
		if slices.Equal(names, own) {
			continue
		}
		for _, gone := range own {
			if !slices.Contains(names, gone) {
				os.Remove(filepath.Join(ways, gone))
			}
		}
		for _, name := range names {
			new := filepath.Join(ways, "."+name)
			if os.WriteFile(new, fmt.Appendf(nil, "#!/bin/sh\nexec '%s' dial '%s' %s\n", program, n.home, name), 0o700) == nil {
				os.Rename(new, filepath.Join(ways, name))
			}
		}
		own = names
	}
}

// asked answers one line of this machine.
func (n *node) asked(c net.Conn) {
	from, begins, err := first(c)
	if err != nil {
		return
	}
	var ask struct {
		Status, Login, Logout bool
		Dial, End, Let        string
	}
	if err := json.Unmarshal(begins, &ask); err != nil {
		c.Write(line(err))
		return
	}
	ctx, over := context.WithTimeout(context.Background(), wait)
	defer over()
	st, err := n.lc.Status(ctx)
	if err != nil {
		c.Write(line(err))
		return
	}
	switch {
	case ask.Dial != "":
		n.dials(ctx, c, from, st, ask.Dial)
		return
	case ask.End != "" || ask.Let != "":
		err = n.sets(cmp.Or(ask.End, ask.Let), ask.End != "")
	case ask.Login:
		err = n.lc.StartLoginInteractive(ctx)
	case ask.Logout:
		err = n.lc.Logout(ctx)
	}
	if err != nil {
		c.Write(line(err))
		return
	}
	n.mu.Lock()
	defer n.mu.Unlock()
	windows := map[string]int{}
	for id, open := range n.links {
		windows[id] = len(open)
	}
	name, login, code, ends := "", "", "", (*time.Time)(nil)
	if st.Self != nil {
		ends = st.Self.KeyExpiry
	}
	if st.Self != nil && st.Self.DNSName != "" {
		name, login = strings.TrimSuffix(st.Self.DNSName, "."), st.User[st.Self.UserID].LoginName
		if drawn, err := qrcode.New("furb://"+name, qrcode.Low); err == nil {
			code = drawn.ToSmallString(false)
		}
	}
	json.NewEncoder(c).Encode(map[string]any{"state": st.BackendState, "url": st.AuthURL, "ends": ends, "name": name, "login": login, "code": code, "devices": n.devices, "windows": windows, "machines": n.machines(st)})
}

// sets ends a device or lets it in again. It is written down before its streams are cut, so one that comes back at that moment is refused.
func (n *node) sets(id string, ends bool) error {
	n.mu.Lock()
	defer n.mu.Unlock()
	one := n.devices[id]
	if one == nil {
		return fmt.Errorf("no device %s came in here", id)
	}
	one.Ended = ends
	if err := n.keeps(); err != nil {
		return err
	}
	if ends {
		for c, over := range n.links[id] {
			c.SetDeadline(time.Now()) // one that does not read holds nobody up
			over()
		}
	}
	return nil
}

func (n *node) dials(ctx context.Context, c net.Conn, from *bufio.Reader, st *ipnstate.Status, name string) {
	all := n.machines(st)
	at := slices.IndexFunc(all, func(one machine) bool { return one.Name == name })
	if at < 0 {
		c.Write(line(errors.New("no machine " + name + " of yours runs furb in your tailnet")))
		return
	}
	far, err := n.ts.Dial(ctx, "tcp", net.JoinHostPort(all[at].ip, fmt.Sprint(port)))
	if err != nil {
		said, _ := json.Marshal(map[string]any{"refused": "", "kind": "fault", "why": name + " is away", "seen": all[at].Seen})
		c.Write(append(said, '\n'))
		return
	}
	defer far.Close()
	c.Write([]byte("{}\n"))
	go func() {
		io.Copy(far, from)
		far.(interface{ CloseWrite() error }).CloseWrite()
	}()
	io.Copy(c, far)
}
